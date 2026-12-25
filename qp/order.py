"""Puts a list in different orders and measures how soon each order reaches what bidders asked."""

from __future__ import annotations

import json
import random
from collections.abc import Callable, Iterable

from .claude import ask, text
from .review import prompt


def _shape(fields: dict) -> dict:
    row = {"id": {"type": "integer"}, **fields}
    return {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": row,
                    "required": list(row),
                    "additionalProperties": False,
                },
            }
        },
        "required": ["items"],
        "additionalProperties": False,
    }


SHAPES = {
    "severity": _shape({"severity": {"type": "number"}}),
    "payer": _shape({"bucket": {"type": "integer", "enum": [1, 2, 3, 4]}, "dollars": {"type": "number"}}),
    "asked": _shape({"chance": {"type": "number"}}),
}


def score(
    kind: str, title: str, items: list[dict], *, model: str, seed: int = 7
) -> tuple[dict[int, dict], float]:
    """Rates every item. The list is shuffled and renumbered, so its first order gives nothing away."""
    order = list(items)
    random.Random(seed).shuffle(order)
    rows = [
        {"id": n, "title": i["title"], "detail": i.get("detail", ""), "question": i.get("question", "")}
        for n, i in enumerate(order, 1)
    ]
    body = f"Tender: {title}\n\n{json.dumps(rows, ensure_ascii=False, indent=0)}"
    turn = ask([[text(body)]], model=model, system=prompt(kind), schema=SHAPES[kind], effort="medium")[0]
    rated = {order[r["id"] - 1]["id"]: r for r in turn.structured["items"] if 1 <= r["id"] <= len(order)}
    missing = [i["id"] for i in items if i["id"] not in rated]
    if missing:
        raise ValueError(f"{kind} left out {missing}")
    return {k: {f: v for f, v in r.items() if f != "id"} for k, r in rated.items()}, turn.cost_usd


# An order is a function from an item's scores to a sort key, smallest first.
ORDERS: dict[str, Callable[[dict], tuple]] = {
    "written": lambda s: (s["place"],),
    "severity": lambda s: (-s["severity"],),
    "payer": lambda s: (s["bucket"], -s["dollars"]),
    "passes": lambda s: (s["bucket"] == 4, -s["dollars"]),
    "dollars": lambda s: (-s["dollars"],),
    "asked": lambda s: (-s["chance"],),
}


def reached(ranking: list[int], wanted: Iterable[list[int]]) -> list[int | None]:
    """For each question, how many items have to be read before one that raises it turns up."""
    place = {item: n for n, item in enumerate(ranking, 1)}
    return [min((place[i] for i in items if i in place), default=None) for items in wanted]


def share_within(places: list[int | None], k: float) -> float:
    return sum(p is not None and p <= k for p in places) / len(places) if places else 0.0


def expected_at_random(count: int, matching: int, k: int) -> float:
    """The chance that at least one of the matching items is among k drawn from the list."""
    if not matching:
        return 0.0
    miss = 1.0
    for i in range(min(k, count)):
        miss *= max(0, count - matching - i) / (count - i)
    return 1 - miss
