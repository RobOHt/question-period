"""Checks what the judge gets to see, and that every pair gets its own verdict back."""

import json

from qp import match as module
from qp.claude import Turn

QUESTIONS = [{"id": 5, "question": "Which pipe?", "answer": "PVC"}]
ITEMS = [{"id": 8, "title": "Pipe", "detail": "Sheet 3 says steel", "question": "Steel or PVC?"}]


def answers(monkeypatch, reply):
    """Replaces the model and keeps what it was sent."""
    sent = []

    def ask(turns, **_):
        sent.append(turns[0][0]["text"])
        return [Turn("", reply(turns[0][0]["text"]), 0.5, 1)]

    monkeypatch.setattr(module, "ask", ask)
    return sent


def test_the_judge_sees_explanations_only_when_asked(monkeypatch):
    sent = answers(monkeypatch, lambda _: {"questions": [{"id": 5, "why": "", "items": [1]}]})
    found, cost = module.match(QUESTIONS, ITEMS, model="none", detail=False)
    assert found[5]["items"] == [8] and cost == 0.5
    module.match(QUESTIONS, ITEMS, model="none")
    assert ["Sheet 3" in s for s in sent] == [False, True]


def test_every_pair_keeps_its_verdict_across_calls(monkeypatch):
    pairs = [({"question": f"q{n}"}, {"title": f"point {n}", "question": ""}) for n in range(25)]

    def reply(text):
        rows = json.loads(text)
        even = [int(r["point"].split()[1]) % 2 == 0 for r in rows]
        return {
            "pairs": [
                {"id": r["id"], "why": r["bidder"], "asks": e, "names": True}
                for r, e in zip(rows, even, strict=True)
            ]
        }

    sent = answers(monkeypatch, reply)
    verdicts, cost = module.hold(pairs, model="none", size=10)
    assert len(sent) == 3 and cost == 1.5
    assert [v["why"] for v in verdicts] == [f"q{n}" for n in range(25)]
    assert [v["asks"] for v in verdicts] == [v["names"] for v in verdicts] == [n % 2 == 0 for n in range(25)]
