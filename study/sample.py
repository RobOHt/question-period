"""Draws pairs that an estimator can mark, to see how far the marking of the models can be trusted.

Half of them are pairs that the second look kept, and half are pairs it threw out. The file to fill in does not say
which is which. The verdicts of the models are in a second file.
"""

from __future__ import annotations

import csv
import random

from .analyse import DATA, final_labels, load, tenders_done
from .run import save

COLUMNS = (
    "number",
    "tender",
    "what a bidder asked",
    "what the owner answered",
    "a point from the list",
    "would sending the point have drawn out this answer (yes or no)",
    "comment",
)


def main(half: int = 25, seed: int = 50) -> None:
    dice = random.Random(seed)
    pairs = {True: [], False: []}
    for t in tenders_done():
        ref = t["ref"]
        labels = final_labels(ref)
        questions = {q["id"]: q for q in load(DATA / "questions" / f"{ref}.json")}
        items = {i["id"]: i for i in load(DATA / "lists" / "sonnet" / f"{ref}.json")["items"]}
        for p in load(DATA / "matches" / f"{ref}.json"):
            if p["list"] == "sonnet" and labels[p["question"]]["about"] == "gap":
                pairs[p["asks"]].append((t, questions[p["question"]], items[p["item"]], p))
    drawn = [pair for some in pairs.values() for pair in dice.sample(some, half)]
    dice.shuffle(drawn)
    with (DATA / "for_an_estimator.csv").open("w", newline="", encoding="utf-8-sig") as file:
        out = csv.writer(file)
        out.writerow(COLUMNS)
        for n, (t, question, item, _) in enumerate(drawn, 1):
            point = f"{item['title']}. {item['question']}"
            out.writerow([n, t["title"], question["question"], question["answer"], point, "", ""])
    save(
        DATA / "for_an_estimator_models.json",
        [
            {"number": n, "ref": t["ref"], **{k: p[k] for k in ("question", "item", "asks", "why")}}
            for n, (t, _, _, p) in enumerate(drawn, 1)
        ],
    )
    print(len(drawn), "pairs")


if __name__ == "__main__":
    main()
