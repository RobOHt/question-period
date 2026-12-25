"""Writes README.md from the template and the results, so that no number in it can drift from the data."""

from __future__ import annotations

import re
import subprocess
import sys

from .analyse import DATA, DEPTHS, load

ROOT = DATA.parent
NAMES = {
    "asked": "Chance that a bidder asks",
    "dollars": "Dollars at stake",
    "written": "As the model wrote it",
    "severity": "Severity",
    "payer": "Who pays",
}


def percent(share: float) -> str:
    return f"{share:.0%}"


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
        "orders_table": "\n".join(rows),
        "largest": max(t["sheets"] for t in load(DATA / "tenders.json")),
        "tests": tests(),
    }
    out["quotes_checked"] = sum(
        quotes.get(k, 0) for k in ("found", "in pieces", "other page", "not found", "no such page")
    )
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
    return (ROOT / "study" / "README.template.md").read_text().format(**known, **said)


if __name__ == "__main__":
    (ROOT / "README.md").write_text(text())
    print("wrote README.md")
