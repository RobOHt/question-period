"""Sorts the gaps by what they are about, to see where the reader is weak. The model does not learn which were raised."""

from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from qp.claude import ask, text

from .analyse import DATA, final_labels, load, tenders_done
from .run import LARGE, MAIN, save

TOPICS = {
    "product": "Which product, material, finish or standard is wanted",
    "size": "A size, quantity, length, depth, level, load or position",
    "extent": "Whether something belongs to the job, or how far the work goes",
    "who": "Who does something, supplies it or pays for it",
    "pay": "How work is measured, or which pay item or unit price covers it",
    "site": "What is on the site today, access to it, working hours, shutdowns and the schedule",
    "papers": "Permits, forms, bonds, insurance, submissions and other rules of the tender or the contract",
}
SYSTEM = f"""You get questions that bidders asked about construction tenders, with the owner's answer and a short note on the gap in the documents behind each one. Say what each question is about. Choose the one topic that fits best.

{chr(10).join(f"`{k}` {v}." for k, v in TOPICS.items())}

When a question is about two topics, take the one that the bidder needs the answer for."""
SHAPE = {
    "type": "object",
    "properties": {
        "rows": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "topic": {"type": "string", "enum": list(TOPICS)}},
                "required": ["id", "topic"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["rows"],
    "additionalProperties": False,
}


def sort(rows: list[dict], model: str) -> tuple[list[str], float]:
    body = json.dumps(
        [{"id": n, **{k: r[k] for k in ("question", "answer", "gap")}} for n, r in enumerate(rows, 1)],
        ensure_ascii=False,
        indent=0,
    )
    turn = ask([[text(body)]], model=model, system=SYSTEM, schema=SHAPE, effort="medium")[0]
    said = {r["id"]: r["topic"] for r in turn.structured["rows"]}
    return [said[n] for n in range(1, len(rows) + 1)], turn.cost_usd


def main(size: int = 84) -> None:
    """The larger model decides, and a second one shows how far the topics depend on who sorts."""
    rows = []
    for t in tenders_done():
        labels = final_labels(t["ref"])
        for q in load(DATA / "questions" / f"{t['ref']}.json"):
            if labels[q["id"]]["about"] == "gap":
                known = {k: q[k] for k in ("question", "answer")}
                rows.append({"ref": t["ref"], "id": q["id"], "gap": labels[q["id"]]["gap"], **known})
    for name, model in (("topics", LARGE), ("topics_second", MAIN)):
        path = DATA / f"{name}.json"
        out = load(path) if path.exists() else {}
        fresh = [r for r in rows if str(r["id"]) not in out.get(r["ref"], {})]
        random.Random(name).shuffle(fresh)
        parts = [fresh[i : i + size] for i in range(0, len(fresh), size)]
        with ThreadPoolExecutor(6) as pool:
            done = list(pool.map(lambda part, model=model: sort(part, model), parts))
        for part, (topics, _) in zip(parts, done, strict=True):
            for row, topic in zip(part, topics, strict=True):
                out.setdefault(row["ref"], {})[str(row["id"])] = topic
        save(path, {ref: dict(sorted(out[ref].items(), key=lambda x: int(x[0]))) for ref in sorted(out)})
        print(f"{model}: {len(fresh)} gaps, ${sum(c for _, c in done):.2f}", file=sys.stderr)
    one, two = (load(DATA / f"{name}.json") for name in ("topics", "topics_second"))
    same = sum(two[r["ref"]][str(r["id"])] == one[r["ref"]][str(r["id"])] for r in rows)
    print(f"both models chose the same topic for {same} of {len(rows)}")


if __name__ == "__main__":
    main()
