"""Builds the answer key, which is every question a bidder asked and what the owner answered."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .claude import ask, text
from .package import read, squash
from .review import prompt

EXTRACT = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "integer"},
                    "number": {"type": "string"},
                    "question": {"type": "string"},
                    "answer": {"type": "string"},
                },
                "required": ["file", "number", "question", "answer"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}
LABEL = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "why": {"type": "string", "description": "The reason, in at most 25 words"},
                    "about": {"type": "string", "enum": ["gap", "settled", "other", "later"]},
                    "kind": {"type": "string", "enum": ["conflict", "missing", "unclear", "none"]},
                    "gap": {"type": "string"},
                },
                "required": ["id", "why", "about", "kind", "gap"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}
ASKED = re.compile(
    r"(?m)^\s*(?:Q(?:uestion)?\s*(?:#|no\.?|n°)?\s*\d+|Question\s*[:\-–]|Q\s*[:.\)]|\d+\s*[.)]?\s*Question)",
    re.IGNORECASE,
)
NUMBER = re.compile(r"(?mi)^\s*Q(?:uestion)?\s*(?:#|no\.?|n°)?\s*(\d{1,3})\b")
NAMED = re.compile(
    r"addend|amend|modif|q\s*&\s*a|\bqa\b|q-a|qa-|question|bid solicitation|clarif|\bq\d+", re.IGNORECASE
)


def sources(folder: Path, cache: Path | None = None) -> list[tuple[str, str, str]]:
    """The files that came later and hold questions, as (date, name, text)."""
    package = read(folder, cache)
    kept = []
    for index, name in enumerate(package.files, 1):
        pages = [p.text for p in package.pages if p.file == index]
        whole = "\n".join(pages)
        hits = len(ASKED.findall(whole))
        if not hits and not (NAMED.search(name) and "?" in whole):
            continue
        if len(pages) > 30:  # a revised specification that happens to hold a question or two
            pages = [t for i, t in enumerate(pages) if i < 6 or ASKED.search(t)]
        date = re.search(r"\d{4}-\d\d-\d\d", name)
        kept.append((date[0] if date else "", name, "\n".join(pages)))
    return sorted(kept)


def extract(later: list[tuple[str, str, str]], *, model: str) -> tuple[list[dict], float]:
    """Copies the questions out, asks again about numbers that were skipped, and checks the wording."""
    body = "\n".join(f'<file id="{i}" name="{n}">\n{t}\n</file>' for i, (_, n, t) in enumerate(later, 1))
    turn = ask([[text(body)]], model=model, system=prompt("extract"), schema=EXTRACT, effort="low")[0]
    rows, cost = turn.structured["questions"], turn.cost_usd
    skipped = skipped_numbers(later, rows)
    if skipped:
        listed = ", ".join(f"file {f} number {n}" for f, n in skipped)
        again = (
            f"{body}\n\nCopy out only these questions and leave out all others: {listed}. "
            "Leave out a number that turns out not to belong to a question."
        )
        turn = ask([[text(again)]], model=model, system=prompt("extract"), schema=EXTRACT, effort="low")[0]
        rows, cost = rows + turn.structured["questions"], cost + turn.cost_usd
    words = [squash(t) for _, _, t in later]
    out = []
    for q in rows:
        shown = [i for i, w in enumerate(words) if covered(q["question"], w) >= 0.9]
        last = q["file"] - 1
        out.append(
            {
                **q,
                "date": later[shown[0] if shown else last][0],
                "answered": later[last][0],
                "source": later[last][1],
                "verbatim": bool(shown) and covered(q["answer"], words[last]) >= 0.9,
            }
        )
    return merge(out), cost


def skipped_numbers(later: list[tuple[str, str, str]], rows: list[dict]) -> list[tuple[int, int]]:
    """Question numbers that are printed in the files and missing from the copy, with the last file they are in."""
    have = {int(n) for q in rows for n in re.findall(r"\d+", q["number"])}
    printed = {}
    for index, (_, _, words) in enumerate(later, 1):
        for n in NUMBER.findall(words):
            printed[int(n)] = index
    return sorted((f, n) for n, f in printed.items() if n not in have)


def covered(copy: str, source: str, size: int = 18) -> float:
    """The share of a copied passage that stands in the source, in pieces, since page breaks cut through it."""
    copy = squash(copy)
    if len(copy) <= size:
        return float(copy in source)
    pieces = [copy[i : i + size] for i in range(0, len(copy) - size + 1, 6)]
    return sum(p in source for p in pieces) / len(pieces)


def merge(questions: list[dict]) -> list[dict]:
    """Keeps each question once, with the first date it was seen and the last answer it got."""
    kept: dict[str, dict] = {}
    for q in sorted(questions, key=lambda q: (q["answered"], q["date"])):
        name = squash(q["question"])[:160]
        if name in kept:
            kept[name].update({k: q[k] for k in ("answer", "answered", "source", "number", "verbatim")})
        else:
            kept[name] = dict(q)
    ordered = sorted(
        kept.values(), key=lambda q: (q["date"], [int(n) for n in re.findall(r"\d+", q["number"])][:1])
    )
    return [{**{k: v for k, v in q.items() if k != "file"}, "id": i} for i, q in enumerate(ordered, 1)]


def label(title: str, questions: list[dict], *, model: str) -> tuple[list[dict], float]:
    rows = [{k: q[k] for k in ("id", "question", "answer")} for q in questions]
    body = f"Tender: {title}\n\n{json.dumps(rows, ensure_ascii=False, indent=1)}"
    turn = ask([[text(body)]], model=model, system=prompt("label"), schema=LABEL, effort="medium")[0]
    labels = {x["id"]: x for x in turn.structured["labels"]}
    missing = [q["id"] for q in questions if q["id"] not in labels]
    if missing:
        raise ValueError(f"no label for {missing}")
    return [labels[q["id"]] for q in questions], turn.cost_usd
