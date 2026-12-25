"""Finds which items of a list raise the points that bidders really asked about."""

from __future__ import annotations

import json
import random

from .claude import ask, text
from .review import prompt

MATCH = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "why": {"type": "string"},
                    "items": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["id", "why", "items"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}


def match(
    questions: list[dict], items: list[dict], *, model: str, seed: int = 1
) -> tuple[dict[int, dict], float]:
    """Returns, for every question id, the ids of the items that raise it.

    The list is shuffled and renumbered first, so that its order says nothing about which items matter.
    """
    order = list(items)
    random.Random(seed).shuffle(order)
    rows = [
        {"id": n, "title": i["title"], "detail": i.get("detail", ""), "question": i.get("question", "")}
        for n, i in enumerate(order, 1)
    ]
    asked = [{"id": q["id"], "question": q["question"], "answer": q["answer"]} for q in questions]
    body = (
        f"<list>\n{json.dumps(rows, ensure_ascii=False, indent=0)}\n</list>\n"
        f"<bidder_questions>\n{json.dumps(asked, ensure_ascii=False, indent=0)}\n</bidder_questions>"
    )
    turn = ask([[text(body)]], model=model, system=prompt("match"), schema=MATCH, effort="medium")[0]
    found = {}
    for row in turn.structured["questions"]:
        found[row["id"]] = {
            "why": row["why"],
            "items": [order[n - 1]["id"] for n in row["items"] if 1 <= n <= len(order)],
        }
    missing = [q["id"] for q in questions if q["id"] not in found]
    if missing:
        raise ValueError(f"no verdict for {missing}")
    return found, turn.cost_usd
