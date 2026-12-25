"""Runs the study, one step after the other. Every answer is kept on disk, so a stopped run goes on where it was.

    python -m study.run building            # all steps for the first round
    python -m study.run civil review judge  # some steps for the second

Needs the tender files in work/files/<ref>/day1 and work/files/<ref>/later. They are not in the repository.
"""

from __future__ import annotations

import json
import random
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from qp.blind import blind
from qp.key import label
from qp.match import hold, match
from qp.order import SHAPES, score
from qp.package import read
from qp.review import review
from qp.still_open import same_answer, still_open

from .analyse import labelled

ROOT = Path(__file__).resolve().parent.parent
DATA, WORK = ROOT / "data", ROOT / "work"
MAIN, SMALL, LARGE = "claude-sonnet-5-6", "claude-haiku-5-5", "claude-opus-5-6"
LISTS = {"sonnet": MAIN, "haiku": SMALL}


def load(path: Path):
    return json.loads(path.read_text())


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n")
    part.rename(path)


def tenders(which: str) -> list[dict]:
    return [t for t in load(DATA / "tenders.json") if which in ("all", t["round"])]


def step_label(t: dict, model: str) -> float:
    questions = load(DATA / "questions" / f"{t['ref']}.json")
    labels, cost = label(t["title"], questions, model=model)
    save(DATA / "labels" / model / f"{t['ref']}.json", labels)
    return cost


def step_review(t: dict, name: str) -> float:
    package = read(WORK / "files" / t["ref"] / "day1", WORK / "pages")
    items, turns = review(package, model=LISTS[name], pictures=WORK / "pictures", effort="medium")
    save(
        DATA / "lists" / name / f"{t['ref']}.json",
        {
            "model": LISTS[name],
            "files": package.files,
            "cost_usd": round(sum(x.cost_usd for x in turns), 4),
            "seconds": round(sum(x.seconds for x in turns)),
            "items": items,
        },
    )
    return sum(x.cost_usd for x in turns)


def step_blind(t: dict, _: str) -> float:
    notice = load(WORK / "notices.json")[t["ref"]]
    items, cost = blind(t["title"], notice, model=MAIN)
    save(
        DATA / "lists" / "blind" / f"{t['ref']}.json",
        {"model": MAIN, "cost_usd": round(cost, 4), "items": items},
    )
    return cost


def step_judge(t: dict, name: str) -> float:
    kind, seed = name.split(":")
    questions = load(DATA / "questions" / f"{t['ref']}.json")
    items = load(DATA / "lists" / kind / f"{t['ref']}.json")["items"]
    found, cost = match(questions, items, model=MAIN, seed=int(seed), detail=False)
    save(DATA / "judge" / kind / f"{t['ref']}.{seed}.json", found)
    return cost


def step_hold(t: dict, _: str) -> float:
    """Collects what either judge run matched on any list and has a larger model look at every pair.

    It sees only what an item asks, as the two kinds of list look alike there. For the items from reading that
    hold, a second pass with the explanation says whether they also name what is wrong.
    """
    questions = {q["id"]: q for q in load(DATA / "questions" / f"{t['ref']}.json")}
    pairs = []
    for kind in ("sonnet", "haiku", "blind"):
        items = {i["id"]: i for i in load(DATA / "lists" / kind / f"{t['ref']}.json")["items"]}
        runs = [load(DATA / "judge" / kind / f"{t['ref']}.{seed}.json") for seed in (1, 2)]
        for q in questions:
            for item in sorted({i for run in runs for i in run[str(q)]["items"]}):
                pairs.append((kind, q, item, items[item]))
    verdicts, spent = hold([(questions[q], item) for _, q, _, item in pairs], model=LARGE, detail=False)
    good = [n for n, v in enumerate(verdicts) if v["asks"] and pairs[n][0] != "blind"]
    why, more = hold([(questions[pairs[n][1]], pairs[n][3]) for n in good], model=LARGE, seed=4)
    names = {n: v["names"] for n, v in zip(good, why, strict=True)}
    rows = [
        {
            "list": k,
            "question": q,
            "item": i,
            "asks": v["asks"],
            "names": names.get(n, False),
            "why": v["why"],
        }
        for n, ((k, q, i, _), v) in enumerate(zip(pairs, verdicts, strict=True))
    ]
    save(DATA / "matches" / f"{t['ref']}.json", rows)
    return spent + more


def step_open(t: dict, _: str) -> float:
    """Asks with the package in hand which questions are still open.

    The questions are ten from each list and every question of the bidders that the labels call a gap, in mixed
    order and without saying where they come from.
    """
    dice = random.Random(f"open {t['ref']}")
    drawn = []
    for kind in ("sonnet", "blind"):
        items = load(DATA / "lists" / kind / f"{t['ref']}.json")["items"]
        drawn += [{"list": kind, "item": i["id"], "question": i["question"]} for i in dice.sample(items, 10)]
    labels = labelled(t["ref"])
    for q in load(DATA / "questions" / f"{t['ref']}.json"):
        if labels[q["id"]]["about"] == "gap":
            drawn.append({"list": "bidder", "item": q["id"], "question": q["question"]})
    dice.shuffle(drawn)
    package = read(WORK / "files" / t["ref"] / "day1", WORK / "pages")
    verdicts, cost = still_open(
        package, [d["question"] for d in drawn], model=LARGE, pictures=WORK / "pictures"
    )
    rows = [{**d, **v} for d, v in zip(drawn, verdicts, strict=True)]
    save(DATA / "open" / f"{t['ref']}.json", rows)
    return cost


def step_settled(t: dict, _: str) -> float:
    """Compares what the package seems to say about a bidder's question with what the owner answered."""
    questions = {q["id"]: q for q in load(DATA / "questions" / f"{t['ref']}.json")}
    rows = [
        r for r in load(DATA / "open" / f"{t['ref']}.json") if r["list"] == "bidder" and r["state"] != "open"
    ]
    known = [{**r, "answer": questions[r["item"]]["answer"]} for r in rows]
    verdicts, cost = same_answer(known, model=LARGE) if known else ([], 0.0)
    save(
        DATA / "settled" / f"{t['ref']}.json",
        {str(r["item"]): v for r, v in zip(rows, verdicts, strict=True)},
    )
    return cost


def step_score(t: dict, name: str) -> float:
    kind, seed = name.split(":")
    items = load(DATA / "lists" / "sonnet" / f"{t['ref']}.json")["items"]
    rated, cost = score(kind, t["title"], items, model=MAIN, seed=int(seed))
    save(DATA / "scores" / kind / f"{t['ref']}.{seed}.json", rated)
    return cost


STEPS = {
    "label": (step_label, [MAIN, LARGE], lambda t, n: DATA / "labels" / n / f"{t['ref']}.json", 8),
    "review": (step_review, ["sonnet"], lambda t, n: DATA / "lists" / n / f"{t['ref']}.json", 6),
    "small": (step_review, ["haiku"], lambda t, n: DATA / "lists" / n / f"{t['ref']}.json", 8),
    "blind": (step_blind, ["blind"], lambda t, n: DATA / "lists" / n / f"{t['ref']}.json", 8),
    "judge": (
        step_judge,
        [f"{k}:{s}" for k in ("sonnet", "haiku", "blind") for s in (1, 2)],
        lambda t, n: DATA / "judge" / n.split(":")[0] / f"{t['ref']}.{n.split(':')[1]}.json",
        8,
    ),
    "hold": (step_hold, ["all"], lambda t, n: DATA / "matches" / f"{t['ref']}.json", 8),
    "open": (step_open, ["all"], lambda t, n: DATA / "open" / f"{t['ref']}.json", 5),
    "settled": (step_settled, ["all"], lambda t, n: DATA / "settled" / f"{t['ref']}.json", 8),
    "score": (
        step_score,
        [f"{k}:{s}" for k in SHAPES for s in (1, 2, 3)],
        lambda t, n: DATA / "scores" / n.split(":")[0] / f"{t['ref']}.{n.split(':')[1]}.json",
        8,
    ),
}


def run(which: str, steps: list[str]) -> bool:
    fine = True
    for step in steps:
        work, names, target, size = STEPS[step]
        todo = [(t, n) for n in names for t in tenders(which) if not target(t, n).exists()]
        started, spent = time.time(), 0.0

        def one(job, work=work, step=step):
            t, n = job
            for tries in (1, 2, 3):
                try:
                    return work(t, n)
                except FileNotFoundError as error:
                    print(f"  {step} {n} {t['ref']} waits for {Path(error.filename).name}", flush=True)
                    return None
                except Exception as error:  # noqa: BLE001  a model can fail in many ways, and the rest should go on
                    print(f"  {step} {n} {t['ref']} try {tries}: {str(error)[:200]}", flush=True)
                    if tries == 3 or "limit" in str(error).lower():
                        traceback.print_exc()
                        return None

        with ThreadPoolExecutor(size) as pool:
            for cost in pool.map(one, todo):
                fine &= cost is not None
                spent += cost or 0
        print(f"{which} {step}: {len(todo)} done, ${spent:.2f}, {time.time() - started:.0f} s", flush=True)
    return fine


if __name__ == "__main__":
    which, *steps = sys.argv[1:] or ["building"]
    sys.exit(0 if run(which, steps or list(STEPS)) else 1)
