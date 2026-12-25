"""Finds which items of a list raise the points that bidders really asked about."""

from __future__ import annotations

import json
import random
from concurrent.futures import ThreadPoolExecutor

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
    questions: list[dict], items: list[dict], *, model: str, seed: int = 1, detail: bool = True
) -> tuple[dict[int, dict], float]:
    """Returns, for every question id, the ids of the items that raise it.

    The list is shuffled and renumbered first, so that its order says nothing about which items matter.
    Without `detail` the judge sees only the title and the question of an item, so that a list written by
    a tool that explains itself looks the same as one that does not.
    """
    order = list(items)
    random.Random(seed).shuffle(order)
    fields = ("title", "detail", "question") if detail else ("title", "question")
    rows = [{"id": n, **{k: i.get(k) or "" for k in fields}} for n, i in enumerate(order, 1)]
    asked = [{"id": q["id"], "question": q["question"], "answer": q.get("answer") or ""} for q in questions]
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


HOLD = {
    "type": "object",
    "properties": {
        "pairs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "why": {"type": "string"},
                    "asks": {"type": "boolean"},
                    "names": {"type": "boolean"},
                },
                "required": ["id", "why", "asks", "names"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["pairs"],
    "additionalProperties": False,
}


def hold(
    pairs: list[tuple[dict, dict]], *, model: str, seed: int = 3, detail: bool = True, size: int = 60
) -> tuple[list[dict], float]:
    """Looks at every match again, one pair at a time, without saying which list the point is from."""
    order = list(range(len(pairs)))
    random.Random(seed).shuffle(order)
    fields = ("title", "detail", "question") if detail else ("title", "question")
    parts = [order[start : start + size] for start in range(0, len(order), size)]

    def one(part: list[int]) -> tuple[dict[int, dict], float]:
        rows = [
            {
                "id": n,
                "bidder": pairs[i][0]["question"],
                "owner": pairs[i][0].get("answer") or "",
                "point": " ".join(pairs[i][1].get(k) or "" for k in fields).strip(),
            }
            for n, i in enumerate(part, 1)
        ]
        turn = ask(
            [[text(json.dumps(rows, ensure_ascii=False, indent=0))]],
            model=model,
            system=prompt("hold"),
            schema=HOLD,
            effort="medium",
        )[0]
        said = {part[r["id"] - 1]: r for r in turn.structured["pairs"] if 1 <= r["id"] <= len(part)}
        missing = [i for i in part if i not in said]
        if missing:
            raise ValueError(f"no word on {len(missing)} pairs")
        return said, turn.cost_usd

    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(one, parts))
    said = {i: row for rows, _ in done for i, row in rows.items()}
    verdicts = [
        {"asks": said[i]["asks"], "names": said[i]["asks"] and said[i]["names"], "why": said[i]["why"]}
        for i in range(len(pairs))
    ]
    return verdicts, sum(cost for _, cost in done)
