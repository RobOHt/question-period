"""Writes README.md from the template and the results, so that no number in it can drift from the data."""

from __future__ import annotations

import math
import re
import subprocess
import sys

from .analyse import DATA, DEPTHS, load
from .publish import key_facts

ROOT = DATA.parent
TOPICS = {
    "site": "Access, hours, shutdowns and the state of the site",
    "who": "Who does it, supplies it or pays for it",
    "papers": "Permits, forms, bonds and rules of the tender",
    "extent": "Whether something is part of the job, and how far it goes",
    "product": "Which product, material or finish",
    "size": "A size, quantity, depth or position",
    "pay": "How work is measured and which pay item covers it",
}
NAMES = {
    "asked": "Chance that a bidder asks",
    "dollars": "Dollars at stake",
    "written": "The model's own order",
    "severity": "Severity",
    "passes": "Dollars, cleanup last, added later",
    "payer": "The four buckets in turn",
}


def percent(share: float) -> str:
    """Rounds a half up, as the page does. Python alone would make 62 of 62.5."""
    return f"{math.floor(100 * share + 0.5)}%"


def points(share: float) -> int:
    return math.floor(100 * share + 0.5)


def words(front: dict | None = None) -> dict:
    """The sentences that depend on how the numbers came out. They are written by hand and checked by a test."""
    return load(DATA / "words.json")


def tests() -> int:
    out = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(re.search(r"(\d+) tests? collected", out.stdout)[1])


def values(results: dict) -> dict:
    c, o, noise = results["coverage"]["all"], results["orders"]["all"], results["noise"]
    gaps, tenders = c["gaps"], results["tenders"]["all"]
    n = gaps["questions"]
    facts = key_facts(results)
    ranked = sorted(NAMES, key=lambda k: -o[k]["20"]["share"])
    rows = [
        f"| {NAMES[k]} | " + " | ".join(percent(o[k][str(d)]["share"]) for d in DEPTHS) + " |" for k in ranked
    ]
    rows.append("| At random | " + " | ".join(percent(o["random"][str(d)]) for d in DEPTHS) + " |")
    out = {
        "tenders": tenders,
        "questions": c["questions"],
        "gaps": n,
        **{
            f"{long}s" if long == "conflict" else long: c["kinds"][long]["questions"]
            for long in ("conflict", "missing", "unclear")
        },
        "noise_drawn": noise["sonnet"]["drawn"],
        "noise_bidder_drawn": noise["bidder"]["drawn"],
        "matched": round(c["items_matched"] / tenders),
        "labels_agree": facts["agreed"],
        "read_minutes": round(c["minutes"]["sonnet"]),
        "orders_table": "\n".join(rows),
        "largest": max(t["sheets"] for t in load(DATA / "tenders.json")),
        "tests": tests(),
    }
    for short, name in (("read", "sonnet"), ("blind", "blind"), ("bidder", "bidder")):
        for state in ("open", "answered", "idle"):
            out[f"noise_{short}_{state}"] = percent(noise[name][state] / noise[name]["drawn"])
    out["settled"] = facts["settled"]
    out["cites"] = facts["cites"]
    out |= {f"cites_{k}": facts[k] for k in ("text", "recognized", "elsewhere", "unread", "missing", "seen")}
    out["topics_table"] = "\n".join(
        f"| {TOPICS[k]} | {row['questions']} | {percent(row['hits']['sonnet'] / row['questions'])}"
        f" | {percent(row['hits']['blind'] / row['questions'])} |"
        for k, row in c["topics"].items()
    )
    for name, part in (("late", "after"), ("early", "before")):
        row = c["dates"][part]
        out[name], out[f"{name}_pct"] = row["questions"], percent(row["hits"]["sonnet"] / row["questions"])
        out[f"{name}_blind_pct"] = percent(row["hits"]["blind"] / row["questions"])
    for name in NAMES:
        out |= {f"{name}_{d}": percent(o[name][str(d)]["share"]) for d in DEPTHS}
    out |= {f"random_{d}": percent(o["random"][str(d)]) for d in DEPTHS}
    made, held = results["checks"], results["comparisons"]
    out |= {
        "early_turns_pct": percent(made["without_last_turn"]),
        "read_cut_pct": percent(gaps["hits"]["read_cut"] / n),
        "said_answered": made["said_to_be_answered"],
        "most_of_all": percent(max(made["first_20_of_all_gaps"].values())),
        "kept_read_pct": percent(made["second_look_kept"]["sonnet"]),
        "kept_blind_pct": percent(made["second_look_kept"]["blind"]),
        "before_read_pct": percent(made["before_the_cut"]["sonnet"] / made["before_the_cut"]["gaps"]),
        "before_blind_pct": percent(made["before_the_cut"]["blind"] / made["before_the_cut"]["gaps"]),
        "comparisons_made": len(DEPTHS) * len(NAMES) * (len(NAMES) - 1) // 2,
        "comparisons_held": len(held),
        "comparisons_table": "\n".join(
            f"| {NAMES[c['better']].removesuffix(', added later')} | {NAMES[c['than']].removesuffix(', added later')}"
            f" | {c['within']} | {points(c['points'])} ({points(c['interval'][0])} to {points(c['interval'][1])})"
            f" | {points(c['civil'])} |"
            for c in held
        ),
    }
    buckets = o["buckets"]
    out |= {f"bucket_{b}_asked": percent(buckets[b]["asked"] / buckets[b]["items"]) for b in "1234"}
    rest = [buckets[b] for b in "123"]
    out["bucket_rest_asked"] = percent(sum(b["asked"] for b in rest) / sum(b["items"] for b in rest))
    again = load(DATA / "judge_test.json")
    for short, name in (("read", "sonnet"), ("blind", "blind")):
        out[f"{short}_missed"] = n - gaps["hits"][name]
        found = {(r["ref"], r["question"]) for r in again if r["list"] == name and r["asks"]}
        out[f"{short}_overlooked"] = len(found) or "none"
    for short, name in (("read", "sonnet"), ("blind", "blind"), ("small", "haiku")):
        out[f"{short}_hits_pct"] = percent(gaps["hits"][name] / n)
        out[f"{short}_named_pct"] = percent(gaps["named"][name] / n)
        low, high = c["intervals"][f"hits {name}"]
        out[f"{short}_hits_range"] = f"{percent(low)} to {percent(high)}"
        out[f"{short}_items"] = round(c["items"][name] / tenders)
        out[f"{short}_cost"] = f"{c['cost_usd'][name] / tenders:.2f}"
    return out


def text() -> str:
    known = values(load(DATA / "results.json"))
    shown = {k: f"{v:,}" if isinstance(v, int) else v for k, v in known.items()}
    said = {f"{k}_words": v.format(**shown) for k, v in words()["readme"].items()}
    return (ROOT / "study" / "README.template.md").read_text().format(**shown, **said)


if __name__ == "__main__":
    (ROOT / "README.md").write_text(text())
    print("wrote README.md")
