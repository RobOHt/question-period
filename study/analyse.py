"""Turns the answers on disk into the numbers on the page. Calls no model.

python study/analyse.py            # writes data/results.json
"""

from __future__ import annotations

import itertools
import json
import math
import random
import statistics
from collections import Counter
from pathlib import Path

from qp.order import ORDERS, expected_at_random, reached, share_within

DATA = Path(__file__).resolve().parent.parent / "data"
LISTS = ("sonnet", "haiku", "blind")
KINDS = ("conflict", "missing", "unclear")
TOPICS = ("site", "who", "papers", "extent", "product", "size", "pay")
DEPTHS = (10, 20, 40)
# The reader, Claude Sonnet 5.6, has training data up to October 2026.
AFTER_TRAINING = "2026-11-01"


def load(path: Path):
    return json.loads(path.read_text())


def labelled(ref: str) -> dict[int, dict]:
    """The label both models gave from the question and the answer, or the decision where they differ."""
    questions = load(DATA / "questions" / f"{ref}.json")
    one, two = (load(DATA / "labels" / m / f"{ref}.json") for m in ("claude-sonnet-5-6", "claude-opus-5-6"))
    path = DATA / "labels" / "decided" / f"{ref}.json"
    decided = {int(k): v for k, v in load(path).items()} if path.exists() else {}
    out = {}
    for q, a, b in zip(questions, one, two, strict=True):
        if q["id"] in decided:
            out[q["id"]] = {**b, **decided[q["id"]], "by": "decided"}
        elif a["about"] == b["about"]:
            # The larger model names the kind of gap.
            out[q["id"]] = {**b, "by": "both"}
        else:
            raise ValueError(
                f"{ref} question {q['id']} is {a['about']} or {b['about']} and nobody has decided"
            )
    return out


def final_labels(ref: str) -> dict[int, dict]:
    """The labels after a look into the package. A gap that the first files already settle is none."""
    out = labelled(ref)
    path = DATA / "settled" / f"{ref}.json"
    for q, verdict in (load(path) if path.exists() else {}).items():
        label = out[int(q)]
        # A decision that was made with this verdict in view stands.
        if verdict["same"] and label["about"] == "gap" and not label.get("after_package"):
            out[int(q)] = {**out[int(q)], "about": "settled", "kind": "none", "by": "package"}
    return out


def raised(ref: str, how: str = "asks") -> dict[str, dict[int, list[int]]]:
    """For each list and question the items that raise it, after the second look.

    An item `asks` when it would have drawn out the same answer, and `names` the gap when it also says what is
    wrong with the documents.
    """
    out = {kind: {} for kind in LISTS}
    for pair in load(DATA / "matches" / f"{ref}.json"):
        if pair[how]:
            out[pair["list"]].setdefault(pair["question"], []).append(pair["item"])
    return out


def quotes(ref: str, data: dict) -> Counter:
    """What became of every citation. Letters that are drawn as lines were read with a text recognition."""
    path = DATA / "ocr.json"
    seen = {
        (r["file"], r["page"], r["quote"]): "recognized" if r["read"] >= 0.9 else "other page"
        for r in (load(path) if path.exists() else {}).get(ref, [])
        if r["read"] >= 0.9 or "elsewhere" in r
    }
    out = Counter()
    for cite in (e for item in data["items"] for e in item["evidence"]):
        state = cite["state"]
        if state == "picture only":
            state = seen.get((data["files"][cite["file"] - 1], cite["page"], cite["quote"]), state)
        out[state] += 1
    return out


def scores(ref: str, items: list[dict]) -> dict[int, dict]:
    """The mean of the three ratings of every item."""
    runs = {
        k: [load(DATA / "scores" / k / f"{ref}.{s}.json") for s in (1, 2, 3)]
        for k in ("severity", "payer", "asked")
    }
    out = {}
    for place, item in enumerate(items, 1):
        i = str(item["id"])
        out[item["id"]] = {
            "place": place,
            "severity": statistics.fmean(r[i]["severity"] for r in runs["severity"]),
            "bucket": statistics.median(r[i]["bucket"] for r in runs["payer"]),
            "dollars": math.exp(statistics.fmean(math.log(max(1.0, r[i]["dollars"])) for r in runs["payer"])),
            "chance": statistics.fmean(r[i]["chance"] for r in runs["asked"]),
        }
    return out


def tender(row: dict) -> dict:
    ref = row["ref"]
    labels, hits, named = final_labels(ref), raised(ref), raised(ref, "names")
    gaps = [q for q, label in labels.items() if label["about"] == "gap"]
    topics = load(DATA / "topics.json")[ref]
    lists = {k: load(DATA / "lists" / k / f"{ref}.json") for k in LISTS}
    items = lists["sonnet"]["items"]
    rated = scores(ref, items)
    found = [q for q in gaps if hits["sonnet"].get(q)]
    rankings = {
        name: [i["id"] for i in sorted(items, key=lambda i, key=key: key(rated[i["id"]]))]
        for name, key in ORDERS.items()
    }
    return {
        "ref": ref,
        "round": row["round"],
        "title": row["title"],
        "labels": Counter(label["about"] for label in labels.values()),
        "gaps": {q: labels[q]["kind"] for q in gaps},
        "topics": {q: topics[str(q)] for q in gaps},
        "late": {q["id"] for q in load(DATA / "questions" / f"{ref}.json") if q["date"] >= AFTER_TRAINING},
        "hits": {k: {q: hits[k].get(q, []) for q in gaps} for k in LISTS},
        "named": {k: {q: named[k].get(q, []) for q in gaps} for k in LISTS},
        "items": {k: len(lists[k]["items"]) for k in LISTS},
        "cost": {k: lists[k]["cost_usd"] for k in LISTS},
        "seconds": {k: lists[k].get("seconds", 0) for k in LISTS},
        "quotes": quotes(ref, lists["sonnet"]),
        "buckets": [
            (int(rated[i["id"]]["bucket"]), any(i["id"] in hits["sonnet"][q] for q in found)) for i in items
        ],
        "rankings": rankings,
        "places": {
            name: dict(zip(found, reached(order, [hits["sonnet"][q] for q in found]), strict=True))
            for name, order in rankings.items()
        },
        "found": found,
    }


def share(tenders: list[dict], order: str, k: int) -> float:
    return share_within([p for t in tenders for p in t["places"][order].values()], k)


def by_chance(tenders: list[dict], k: int) -> float:
    each = [
        expected_at_random(t["items"]["sonnet"], len(t["hits"]["sonnet"][q]), k)
        for t in tenders
        for q in t["found"]
    ]
    return sum(each) / len(each) if each else 0.0


def interval(tenders: list[dict], measure, times: int = 4000, seed: int = 11) -> tuple[float, float]:
    """The middle 95 percent of a measure when the tenders are drawn again with replacement."""
    dice = random.Random(seed)
    drawn = sorted(measure([dice.choice(tenders) for _ in tenders]) for _ in range(times))
    return drawn[int(0.025 * times)], drawn[int(0.975 * times) - 1]


def later(tenders: list[dict], kind: str) -> float:
    """How much larger the share of raised gaps is among those answered after the reader's training data ends."""
    share = {}
    for late in (True, False):
        some = [bool(t["hits"][kind][q]) for t in tenders for q in t["gaps"] if (q in t["late"]) == late]
        share[late] = sum(some) / len(some) if some else 0.0
    return share[True] - share[False]


def coverage(tenders: list[dict]) -> dict:
    pairs = [(t, q) for t in tenders for q in t["gaps"]]

    def count(some: list[tuple[dict, int]], how: str, *lists: str) -> int:
        return sum(all(t[how][k][q] for k in lists) for t, q in some)

    def cut(some: list[tuple[dict, int]], how: str) -> float:
        """What is left of the list from reading when it is cut at random to the length of the other one."""
        return round(
            sum(
                expected_at_random(t["items"]["sonnet"], len(t[how]["sonnet"][q]), t["items"]["blind"])
                for t, q in some
            ),
            1,
        )

    def table(some: list[tuple[dict, int]]) -> dict:
        out = {"questions": len(some)}
        for how in ("hits", "named"):
            read, blind, both = (
                count(some, how, "sonnet"),
                count(some, how, "blind"),
                count(some, how, "sonnet", "blind"),
            )
            out[how] = {
                **{k: count(some, how, k) for k in LISTS},
                "both": both,
                "only_read": read - both,
                "only_blind": blind - both,
                "neither": len(some) - read - blind + both,
                "read_cut": cut(some, how),
            }
        return out

    return {
        "questions": sum(sum(t["labels"].values()) for t in tenders),
        "labels": dict(sum((t["labels"] for t in tenders), Counter())),
        "gaps": table(pairs),
        "kinds": {kind: table([(t, q) for t, q in pairs if t["gaps"][q] == kind]) for kind in KINDS},
        "topics": {topic: table([(t, q) for t, q in pairs if t["topics"][q] == topic]) for topic in TOPICS},
        "dates": {
            "before": table([(t, q) for t, q in pairs if q not in t["late"]]),
            "after": table([(t, q) for t, q in pairs if q in t["late"]]),
        },
        "change_after_training": {
            k: {"points": later(tenders, k), "interval": interval(tenders, lambda ts, k=k: later(ts, k))}
            for k in ("sonnet", "blind")
        },
        "intervals": {
            f"{how} {k}": interval(
                tenders,
                lambda ts, how=how, k=k: (
                    sum(bool(h) for t in ts for h in t[how][k].values()) / sum(len(t["gaps"]) for t in ts)
                ),
            )
            for how in ("hits", "named")
            for k in LISTS
        },
        "items": {k: sum(t["items"][k] for t in tenders) for k in LISTS},
        "items_matched": sum(len({i for h in t["hits"]["sonnet"].values() for i in h}) for t in tenders),
        "cost_usd": {k: round(sum(t["cost"][k] for t in tenders), 2) for k in LISTS},
        "minutes": {k: round(statistics.median(t["seconds"][k] for t in tenders) / 60, 1) for k in LISTS},
        "quotes": dict(sum((t["quotes"] for t in tenders), Counter())),
    }


def orders(tenders: list[dict]) -> dict:
    out = {
        "found": sum(len(t["found"]) for t in tenders),
        "random": {k: by_chance(tenders, k) for k in DEPTHS},
    }
    for name in ORDERS:
        out[name] = {
            k: {
                "share": share(tenders, name, k),
                "over_random": interval(tenders, lambda ts, k=k, n=name: share(ts, n, k) - by_chance(ts, k)),
            }
            for k in DEPTHS
        }
    marks = [mark for t in tenders for mark in t["buckets"]]
    out["buckets"] = {
        b: {"items": sum(k == b for k, _ in marks), "asked": sum(k == b and asked for k, asked in marks)}
        for b in (1, 2, 3, 4)
    }
    out["differences"] = {
        f"{a} - {b}": {
            k: {
                "points": share(tenders, a, k) - share(tenders, b, k),
                "interval": interval(tenders, lambda ts, k=k, a=a, b=b: share(ts, a, k) - share(ts, b, k)),
            }
            for k in DEPTHS
        }
        for a, b in (
            ("payer", "severity"),
            ("passes", "severity"),
            ("payer", "passes"),
            ("dollars", "severity"),
            ("asked", "severity"),
            ("asked", "payer"),
            ("severity", "written"),
            ("asked", "written"),
        )
    }
    return out


def comparisons(groups: dict[str, list[dict]]) -> list[dict]:
    """Every pair of orders at every depth, by the rule of the protocol.

    One order is better than another when the interval of the difference leaves out zero in the first round and the
    difference has the same sign in the second.
    """
    out = []
    for a, b in itertools.combinations(ORDERS, 2):
        for k in DEPTHS:

            def gap(tenders: list[dict], a=a, b=b, k=k) -> float:
                return share(tenders, a, k) - share(tenders, b, k)

            first, second = gap(groups["building"]), gap(groups["civil"])
            low, high = interval(groups["building"], gap)
            if low <= 0 <= high or first * second <= 0:
                continue
            row = {
                "better": a,
                "than": b,
                "within": k,
                "points": first,
                "interval": (low, high),
                "civil": second,
            }
            if first < 0:
                row |= {"better": b, "than": a, "points": -first, "interval": (-high, -low), "civil": -second}
            out.append(row)
    return out


def checks(tenders: list[dict]) -> dict:
    """What a reader needs to weigh the main numbers."""
    gaps = sum(len(t["gaps"]) for t in tenders)
    before = {"gaps": 0, **dict.fromkeys(LISTS, 0)}
    kept = {k: Counter() for k in LISTS}
    early = answered = settled = 0
    for t in tenders:
        ref = t["ref"]
        hits = raised(ref)
        for q, label in labelled(ref).items():
            if label["about"] == "gap":
                before["gaps"] += 1
                for k in LISTS:
                    before[k] += bool(hits[k].get(q))
        for pair in load(DATA / "matches" / f"{ref}.json"):
            kept[pair["list"]][pair["asks"]] += 1
        turn = {i["id"]: i["turn"] for i in load(DATA / "lists" / "sonnet" / f"{ref}.json")["items"]}
        last = max(turn.values())
        early += sum(any(turn[i] < last for i in items) for items in t["hits"]["sonnet"].values())
        rows = load(DATA / "open" / f"{ref}.json")
        answered += sum(r["list"] == "bidder" and r["state"] != "open" for r in rows)
        settled += sum(label["by"] == "package" for label in final_labels(ref).values())
    return {
        "before_the_cut": before,
        "without_last_turn": early / gaps,
        "second_look_kept": {k: c[True] / c.total() for k, c in kept.items()},
        "said_to_be_answered": answered,
        "taken_out": settled,
        "first_20_of_all_gaps": {
            name: sum(p <= 20 for t in tenders for p in t["places"][name].values()) / gaps for name in ORDERS
        },
    }


def noise() -> dict | None:
    """How many of the questions drawn from each list were still open with the whole package in hand."""
    rows = [r for path in sorted((DATA / "open").glob("*.json")) for r in load(path)]
    if not rows:
        return None
    out = {}
    for kind in ("sonnet", "blind", "bidder"):
        some = [r for r in rows if r["list"] == kind]
        states = Counter(r["state"] for r in some)
        out[kind] = {"drawn": len(some), **{s: states[s] for s in ("open", "answered", "idle")}}
    return out | {"tenders": len(list((DATA / "open").glob("*.json")))}


def tenders_done() -> list[dict]:
    return [r for r in load(DATA / "tenders.json") if (DATA / "matches" / f"{r['ref']}.json").exists()]


def main() -> None:
    rows = tenders_done()
    done = [tender(r) for r in rows]
    groups = {
        "building": [t for t in done if t["round"] == "building"],
        "civil": [t for t in done if t["round"] == "civil"],
        "all": done,
    }
    groups = {k: v for k, v in groups.items() if v}
    result = {
        "tenders": {k: len(v) for k, v in groups.items()},
        "coverage": {k: coverage(v) for k, v in groups.items()},
        "orders": {k: orders(v) for k, v in groups.items()},
        "comparisons": comparisons(groups),
        "checks": checks(done),
        "noise": noise(),
        "each": [
            {k: t[k] for k in ("ref", "round", "title", "labels", "items", "rankings")}
            | {
                "gaps": len(t["gaps"]),
                "raised": {k: sum(bool(h) for h in t["hits"][k].values()) for k in LISTS},
                "named": {k: sum(bool(h) for h in t["named"][k].values()) for k in LISTS},
            }
            for t in done
        ],
    }
    (DATA / "results.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    for name, c in result["coverage"].items():
        print(f"\n{name}: {result['tenders'][name]} tenders, {c['questions']} questions {c['labels']}")
        for part, row in [("all", c["gaps"]), *c["kinds"].items(), *c["topics"].items(), *c["dates"].items()]:
            for how in ("hits", "named"):
                x, n = row[how], row["questions"] or 1
                print(
                    f"  {part:9}{how:6}{n:4}  read {x['sonnet']:3} {x['sonnet'] / n:4.0%}  small {x['haiku']:3} {x['haiku'] / n:4.0%}"
                    f"  not read {x['blind']:3} {x['blind'] / n:4.0%}  both {x['both']} only read {x['only_read']}"
                    f" only blind {x['only_blind']} neither {x['neither']}  read cut to length {x['read_cut']}"
                )
        print("  intervals", {k: f"{a:.0%} to {b:.0%}" for k, (a, b) in c["intervals"].items()})
        print(
            "  items",
            c["items"],
            "matched",
            c["items_matched"],
            "cost",
            c["cost_usd"],
            "minutes",
            c["minutes"],
        )
        print("  quotes", c["quotes"])
        o = result["orders"][name]
        print(f"  found {o['found']}   " + "  ".join(f"first {k}" for k in DEPTHS))
        print("   random   " + "  ".join(f"{o['random'][k]:7.0%}" for k in DEPTHS))
        for n in ORDERS:
            print(f"   {n:9}" + "  ".join(f"{o[n][k]['share']:7.0%}" for k in DEPTHS))
        for n, d in o["differences"].items():
            print(
                f"   {n:20}"
                + "  ".join(
                    f"{d[k]['points']:+.0%} ({d[k]['interval'][0]:+.0%} to {d[k]['interval'][1]:+.0%})"
                    for k in DEPTHS
                )
            )

    print("\nnoise", result["noise"])


if __name__ == "__main__":
    main()
