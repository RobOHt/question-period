"""Looks for matches that the judge overlooked.

For every gap that no item of a list was matched with, this takes the four items whose words are closest to the
question and puts them through the same second look as the matches. Every pair that holds is a hit the judge missed.
"""

from __future__ import annotations

import math
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from qp.match import hold

from .analyse import DATA, final_labels, load, raised, tenders_done
from .run import LARGE, save


def words(value: str) -> list[str]:
    return [w[:7] for w in re.findall(r"[a-z0-9]{3,}", value.lower())]


def nearest(question: str, items: list[dict], count: int) -> list[dict]:
    """The items that share the most telling words with the question."""
    texts = [Counter(words(" ".join(i.get(k) or "" for k in ("title", "detail", "question")))) for i in items]
    seen = Counter(w for t in texts for w in t)
    rare = {w: math.log((1 + len(items)) / (1 + n)) + 0.1 for w, n in seen.items()}

    def size(bag: Counter) -> float:
        return math.sqrt(sum((n * rare.get(w, 0)) ** 2 for w, n in bag.items())) or 1.0

    asked = Counter(words(question))

    def closeness(bag: Counter) -> float:
        shared = sum(n * bag[w] * rare[w] ** 2 for w, n in asked.items() if w in bag)
        return shared / size(bag) / size(asked)

    ranked = sorted(range(len(items)), key=lambda i: -closeness(texts[i]))
    return [items[i] for i in ranked[:count]]


def main(count: int = 4, size: int = 60) -> None:
    pairs, names = [], []
    for row in tenders_done():
        ref = row["ref"]
        labels, hits = final_labels(ref), raised(ref)
        for kind in ("sonnet", "blind"):
            items = load(DATA / "lists" / kind / f"{ref}.json")["items"]
            looked_at = {
                (p["question"], p["item"])
                for p in load(DATA / "matches" / f"{ref}.json")
                if p["list"] == kind
            }
            for q in load(DATA / "questions" / f"{ref}.json"):
                if labels[q["id"]]["about"] != "gap" or hits[kind].get(q["id"]):
                    continue
                for item in nearest(f"{q['question']} {labels[q['id']]['gap']}", items, count):
                    if (q["id"], item["id"]) not in looked_at:
                        pairs.append((q, item))
                        names.append({"ref": ref, "list": kind, "question": q["id"], "item": item["id"]})
    parts = [pairs[i : i + size] for i in range(0, len(pairs), size)]
    with ThreadPoolExecutor(8) as pool:
        done = list(pool.map(lambda part: hold(part, model=LARGE, seed=5), parts))
    rows = [{**n, **v} for n, v in zip(names, [v for part, _ in done for v in part], strict=True)]
    save(DATA / "judge_test.json", rows)
    for kind in ("sonnet", "blind"):
        some = [r for r in rows if r["list"] == kind]
        gaps = {(r["ref"], r["question"]) for r in some}
        for how in ("asks", "names"):
            more = {(r["ref"], r["question"]) for r in some if r[how]}
            print(
                f"{kind}: {len(more)} of {len(gaps)} missed gaps have a near item that {how}, {len(some)} pairs"
            )
    print(f"${sum(c for _, c in done):.2f}", file=sys.stderr)


if __name__ == "__main__":
    main()
