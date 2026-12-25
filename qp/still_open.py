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
    package: Package, questions: list[str], *, model: str, pictures: Path
) -> tuple[list[dict], float]:
    rows = json.dumps(
        [{"id": n, "question": q} for n, q in enumerate(questions, 1)], ensure_ascii=False, indent=0
    )
    parts = [*content(package, pictures), text(f"<questions>\n{rows}\n</questions>\n\nDecide each question.")]
    turn = ask([parts], model=model, system=prompt("open"), schema=SHAPE, effort="medium")[0]
    said = {r["id"]: r for r in turn.structured["questions"]}
    missing = [n for n in range(1, len(questions) + 1) if n not in said]
    if missing:
        raise ValueError(f"no word on {missing}")
    return [
        {"state": said[n]["state"], "why": said[n]["why"], "evidence": check(package, said[n]["evidence"])}
        for n in range(1, len(questions) + 1)
    ], turn.cost_usd
