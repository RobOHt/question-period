"""Checks with the whole package in hand whether a question still has to be asked."""

from __future__ import annotations

import json
from pathlib import Path

from .claude import ask, text
from .package import Package
from .review import check, content, prompt

STATES = ("open", "answered", "idle")
SHAPE = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "why": {"type": "string"},
                    "state": {"type": "string", "enum": list(STATES)},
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
                "required": ["id", "why", "state", "evidence"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}


def still_open(
    package: Package, questions: list[str], *, model: str, pictures: Path, size: int = 30
) -> tuple[list[dict], float]:
    """Asks about `size` questions at a time in one conversation, so that the package is paid for once."""
    turns = []
    for start in range(0, len(questions), size):
        rows = json.dumps(
            [{"id": n, "question": q} for n, q in enumerate(questions[start : start + size], start + 1)],
            ensure_ascii=False,
            indent=0,
        )
        turns.append([text(f"<questions>\n{rows}\n</questions>\n\nDecide each of these questions.")])
    turns[0] = [*content(package, pictures), *turns[0]]
    done = ask(turns, model=model, system=prompt("open"), schema=SHAPE, effort="medium", timeout=2400)
    said = {r["id"]: r for turn in done for r in turn.structured["questions"]}
    missing = [n for n in range(1, len(questions) + 1) if n not in said]
    if missing:
        raise ValueError(f"no word on {missing}")
    return [
        {"state": said[n]["state"], "why": said[n]["why"], "evidence": check(package, said[n]["evidence"])}
        for n in range(1, len(questions) + 1)
    ], sum(turn.cost_usd for turn in done)


SAME = {
    "type": "object",
    "properties": {
        "rows": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "why": {"type": "string"},
                    "same": {"type": "boolean"},
                },
                "required": ["id", "why", "same"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["rows"],
    "additionalProperties": False,
}


def same_answer(rows: list[dict], *, model: str) -> tuple[list[dict], float]:
    """Says whether the passage that seems to answer a question gives the answer that the owner gave later."""
    body = [
        {
            "id": n,
            "question": r["question"],
            "owner": r["answer"],
            "reading": r["why"],
            "passages": [e["quote"] for e in r["evidence"] if e["quote"]],
        }
        for n, r in enumerate(rows, 1)
    ]
    turn = ask(
        [[text(json.dumps(body, ensure_ascii=False, indent=0))]],
        model=model,
        system=prompt("same"),
        schema=SAME,
        effort="medium",
    )[0]
    said = {r["id"]: r for r in turn.structured["rows"]}
    missing = [n for n in range(1, len(rows) + 1) if n not in said]
    if missing:
        raise ValueError(f"no word on {missing}")
    return [{"same": said[n]["same"], "why": said[n]["why"]} for n in range(1, len(rows) + 1)], turn.cost_usd
