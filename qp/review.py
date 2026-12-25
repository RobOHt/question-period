"""Has a model read a package as issued and list what a bidder would have to ask."""

from __future__ import annotations

import re
from concurrent.futures import ProcessPoolExecutor
from importlib.resources import files
from pathlib import Path

from .claude import Turn, ask, picture, text
from .package import Package, blocks, render, squash

ITEM = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "The point in at most 15 words"},
        "detail": {
            "type": "string",
            "description": "What disagrees, is missing or is unclear, in one to three sentences",
        },
        "question": {"type": "string", "description": "The question as it would be sent to the owner"},
        "kind": {"type": "string", "enum": ["conflict", "missing", "unclear"]},
        "trade": {"type": "string", "description": "The trade that prices it, such as electrical or roofing"},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "integer"},
                    "page": {"type": "integer"},
                    "quote": {"type": "string"},
                },
                "required": ["file", "page", "quote"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "detail", "question", "kind", "trade", "evidence"],
    "additionalProperties": False,
}
LIST = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": ITEM}},
    "required": ["items"],
    "additionalProperties": False,
}


def prompt(name: str) -> str:
    return files("qp").joinpath(f"prompts/{name}.md").read_text()


def content(package: Package, pictures: Path) -> list[dict]:
    """The package as one message, with the pictures drawn in parallel."""
    parts = list(blocks(package))
    with ProcessPoolExecutor() as pool:
        drawn = {
            i: pool.submit(render, package, page, box, pictures)
            for i, (_, page, box) in enumerate(parts)
            if page
        }
        return [
            picture(drawn[i].result()) if i in drawn else text(words) for i, (words, _, _) in enumerate(parts)
        ]


def review(
    package: Package, *, model: str, pictures: Path, effort: str = "high"
) -> tuple[list[dict], list[Turn]]:
    asks = [part.strip() for part in prompt("turns").split("\n---\n")]
    first = content(package, pictures) + [text(asks[0])]
    turns = ask(
        [first, *([text(a)] for a in asks[1:])],
        model=model,
        system=prompt("review"),
        schema=LIST,
        effort=effort,
    )
    items = []
    for number, turn in enumerate(turns, 1):
        for item in (turn.structured or {}).get("items", []):
            items.append(
                {"id": len(items) + 1, "turn": number, **item, "evidence": check(package, item["evidence"])}
            )
    return items, turns


def words(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{2,}", value.lower()))


def check(package: Package, evidence: list[dict]) -> list[dict]:
    """Looks up every quote on the page it names. Says so when the page has no text to look in."""
    found = []
    for cite in evidence:
        page = package.page(cite["file"], cite["page"])
        quote = squash(cite["quote"])
        if page is None:
            state = "no such page"
        elif not quote:
            state = "seen"
        elif quote in squash(page.text):
            state = "found"
        elif words(cite["quote"]) <= words(page.text):
            state = "in pieces"  # the file holds the lines of the page in another order
        elif page.is_sheet or page.printed < 1000:
            state = "picture only"  # many drawing programs draw the letters as lines
        elif any(quote in squash(p.text) for p in package.pages if p.file == cite["file"]):
            state = "other page"
        else:
            state = "not found"
        found.append({**cite, "state": state})
    return found
