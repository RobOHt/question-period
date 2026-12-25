"""Tests the judge from the other side. How often does the second look accept a pair the judge did not match?

Draws pairs of a gap question and an item from the same tender that neither run of the judge had matched, and
puts them through the same second look. Every one that holds is a match the judge missed, or a second look that
is too generous. Both would matter.
"""

from __future__ import annotations

import json
import random
import sys

from qp.match import hold

from .analyse import DATA, final_labels, load, tenders_done
from .run import LARGE, save


def main(per_tender: int = 12, seed: int = 5) -> None:
    dice = random.Random(seed)
    pairs, names = [], []
    for row in tenders_done():
        ref = row["ref"]
        labels = final_labels(ref)
        questions = {
            q["id"]: q for q in load(DATA / "questions" / f"{ref}.json") if labels[q["id"]]["about"] == "gap"
        }
        items = {i["id"]: i for i in load(DATA / "lists" / "sonnet" / f"{ref}.json")["items"]}
        runs = [load(DATA / "judge" / "sonnet" / f"{ref}.{s}.json") for s in (1, 2)]
        matched = {(int(q), i) for run in runs for q, v in run.items() for i in v["items"]}
        free = [(q, i) for q in questions for i in items if (q, i) not in matched]
        for q, i in dice.sample(free, min(per_tender, len(free))):
            pairs.append((questions[q], items[i]))
            names.append({"ref": ref, "question": q, "item": i})
    out, spent = [], 0.0
    for start in range(0, len(pairs), 60):
        verdicts, cost = hold(pairs[start : start + 60], model=LARGE, seed=seed)
        spent += cost
        out += verdicts
    rows = [{**n, **v} for n, v in zip(names, out, strict=True)]
    save(DATA / "judge_test.json", rows)
    asks, names_it = (sum(r[k] for r in rows) for k in ("asks", "names"))
    print(
        f"{asks} of {len(rows)} unmatched pairs ask for the same and {names_it} name the gap, ${spent:.2f}",
        file=sys.stderr,
    )
    print(json.dumps([r for r in rows if r["asks"]], indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
