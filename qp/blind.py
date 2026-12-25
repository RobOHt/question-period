"""A list written from the notice alone. It shows how much of a match is only experience with the kind of job."""

from __future__ import annotations

from .claude import ask, text
from .review import prompt

BLIND = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"title": {"type": "string"}, "question": {"type": "string"}},
                "required": ["title", "question"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def blind(title: str, notice: str, *, model: str) -> tuple[list[dict], float]:
    turn = ask(
        [[text(f"Tender: {title}\n\n{notice}")]],
        model=model,
        system=prompt("blind"),
        schema=BLIND,
        effort="medium",
    )[0]
    return [{"id": n, "detail": "", **i} for n, i in enumerate(turn.structured["items"], 1)], turn.cost_usd
