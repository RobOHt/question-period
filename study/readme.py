"""Writes README.md from the template and the results, so that no number in it can drift from the data."""

from __future__ import annotations

import math
import re
import subprocess
import sys

from .analyse import DATA, DEPTHS, load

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
    "written": "As the model wrote it",
    "severity": "Severity",
    "payer": "Who pays",
}


def percent(share: float) -> str:
    """Rounds a half up, as the page does. Python alone would make 62 of 62.5."""
    return f"{math.floor(100 * share + 0.5)}%"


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
    quotes = c["quotes"]
    agree = sum(
        a["about"] == b["about"]
        for t in load(DATA / "tenders.json")
        for a, b in zip(
            load(DATA / "labels" / "claude-sonnet-5-6" / f"{t['ref']}.json"),
            load(DATA / "labels" / "claude-opus-5-6" / f"{t['ref']}.json"),
            strict=True,
        )
    )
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
        "noise_read_open": percent(noise["sonnet"]["open"] / noise["sonnet"]["drawn"]),
        "noise_blind_open": percent(noise["blind"]["open"] / noise["blind"]["drawn"]),
        "quotes_found": quotes.get("found", 0) + quotes.get("in pieces", 0),
        "quotes_missing": quotes.get("not found", 0) + quotes.get("no such page", 0),
        "quotes_picture": quotes.get("picture only", 0),
        "labels_agree": agree,
        "read_minutes": round(c["minutes"]["sonnet"]),
        "orders_table": "\n".join(rows),
        "largest": max(t["sheets"] for t in load(DATA / "tenders.json")),
        "tests": tests(),
    }
    out["quotes_checked"] = sum(
        quotes.get(k, 0) for k in ("found", "in pieces", "other page", "not found", "no such page")
    )
    out["quotes_elsewhere"] = quotes.get("other page", 0)
    out["topics_table"] = "\n".join(
        f"| {TOPICS[k]} | {row['questions']} | {percent(row['hits']['sonnet'] / row['questions'])}"
        f" | {percent(row['hits']['blind'] / row['questions'])} |"
        for k, row in c["topics"].items()
    )
    for name, part in (("late", "after"), ("early", "before")):
        row = c["dates"][part]
        out[name], out[f"{name}_pct"] = row["questions"], percent(row["hits"]["sonnet"] / row["questions"])
    for name in NAMES:
        out |= {f"{name}_{d}": percent(o[name][str(d)]["share"]) for d in DEPTHS}
    out |= {f"random_{d}": percent(o["random"][str(d)]) for d in DEPTHS}
    for part in ("building", "civil"):
        gap = results["orders"][part]["differences"]["payer - severity"]["20"]
        low, high = sorted(abs(round(100 * x)) for x in gap["interval"])
        out |= {f"gap_{part}": abs(round(100 * gap["points"])), f"low_{part}": low, f"high_{part}": high}
    for b in "13":
        bucket = o["buckets"][b]
        out[f"bucket_{b}_items"] = round(bucket["items"] / tenders)
        out[f"bucket_{b}_asked"] = percent(bucket["asked"] / bucket["items"])
    again = load(DATA / "judge_test.json")
    for short, name in (("read", "sonnet"), ("blind", "blind")):
        out[f"{short}_missed"] = n - gaps["hits"][name]
        found = {(r["ref"], r["question"]) for r in again if r["list"] == name and r["asks"]}
        out[f"{short}_overlooked"] = len(found) or "none"
    for short, name in (("read", "sonnet"), ("blind", "blind"), ("small", "haiku")):
        out[f"{short}_hits_pct"] = percent(gaps["hits"][name] / n)
        out[f"{short}_named_pct"] = percent(gaps["named"][name] / n)
        out[f"{short}_items"] = round(c["items"][name] / tenders)
        out[f"{short}_cost"] = f"{c['cost_usd'][name] / tenders:.2f}"
    return out


def text() -> str:
    results = load(DATA / "results.json")
    known = values(results)
    said = {f"{k}_words": v.format(**known) for k, v in words()["readme"].items()}
    shown = {k: f"{v:,}" if isinstance(v, int) else v for k, v in known.items()}
    return (ROOT / "study" / "README.template.md").read_text().format(**shown, **said)


if __name__ == "__main__":
    (ROOT / "README.md").write_text(text())
    print("wrote README.md")
