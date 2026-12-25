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


def test_nobody_can_be_reached_through_the_answers():
    for path in (DATA / "questions").glob("*.json"):
        words = " ".join(f"{q['question']} {q['answer']}" for q in json.loads(path.read_text()))
        assert not re.findall(r"[\w.+-]+@[\w-]+\.\w+", words), path.stem
        assert not re.findall(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b", words), path.stem
