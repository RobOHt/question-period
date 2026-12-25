"""Checks that what is published says what the results say."""

import json
import re

from study import readme
from study.analyse import DATA

ROOT = DATA.parent
WEB = ROOT / "web"


def test_the_readme_comes_from_the_results():
    assert (ROOT / "README.md").read_text() == readme.text(), "run python -m study.readme"


def test_the_page_has_the_numbers_of_the_results():
    front, results = (json.loads(p.read_text()) for p in (WEB / "data" / "front.json", DATA / "results.json"))
    for part in ("coverage", "orders", "noise"):
        assert front[part] == results[part], "run python -m study.publish"
    assert front["words"] == json.loads((DATA / "words.json").read_text())
    assert (
        len(front["tenders"])
        == results["tenders"]["all"]
        == len(json.loads((DATA / "tenders.json").read_text()))
    )


def test_the_pairs_have_their_pictures():
    pairs = json.loads((WEB / "data" / "pairs.json").read_text())
    assert pairs
    for pair in pairs:
        assert pair["crops"] and all((WEB / "crops" / c["file"]).stat().st_size > 2000 for c in pair["crops"])
        assert all(c["url"].startswith("https://canadabuys.canada.ca/") for c in pair["crops"])


def test_nobody_can_be_reached_through_the_data():
    folders = ("questions", "keys", "lists", "matches", "open", "settled", "labels")
    for path in (p for name in folders for p in (DATA / name).rglob("*.json")):
        words = path.read_text()
        assert not re.findall(r"\(?\b[2-9]\d{2}\)?[ .-]\d{3}[ .-]\d{4}\b", words), path
        # Two public mailboxes for bids are part of what a list says is contradictory
        people = [
            m
            for m in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", words)
            if not re.search(r"bid|soumission", m)
        ]
        assert not people, path


def test_what_is_written_by_hand_agrees_with_the_results():
    results = json.loads((DATA / "results.json").read_text())
    orders = {k: v["20"]["share"] for k, v in results["orders"]["all"].items() if k in readme.NAMES}
    # "in four orders out of five", where the page leaves out plain dollars
    halves = {k for k, share in orders.items() if 0.47 <= share <= 0.55}
    assert halves == {"written", "severity", "passes", "dollars", "asked"}
    held = {(c["better"], c["than"], c["within"]): round(100 * c["civil"]) for c in results["comparisons"]}
    for than in ("dollars", "passes", "payer"):
        assert all(("asked", than, k) in held for k in (10, 20, 40))
    assert {held["asked", "passes", k] for k in (10, 20, 40)} <= {1, 2, 3}
    assert not any(than == "severity" for _, than, _ in held)
    c = results["coverage"]["all"]
    assert 0.3 < c["gaps"]["hits"]["blind"] / c["gaps"]["questions"] < 0.37  # about a third
    site = c["topics"]["site"]
    assert site["hits"]["blind"] / site["questions"] > 0.5  # a list from experience has most of them
    low, high = c["change_after_training"]["sonnet"]["interval"]
    assert low < 0 < high  # a difference that could be chance
    noise = results["noise"]
    rate = {k: noise[k]["open"] / noise[k]["drawn"] for k in ("sonnet", "blind", "bidder")}
    assert abs(rate["sonnet"] - rate["bidder"]) < 0.1 < rate["bidder"] - rate["blind"]
