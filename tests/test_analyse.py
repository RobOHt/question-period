"""Checks the analysis on a study small enough to work out by hand."""

import json

import pytest

from study import analyse


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def study(tmp_path, monkeypatch):
    monkeypatch.setattr(analyse, "DATA", tmp_path)
    write(
        tmp_path / "tenders.json",
        [{"ref": "a", "round": "building", "title": "A"}, {"ref": "b", "round": "civil", "title": "B"}],
    )
    for ref, about in (("a", ["gap", "gap", "gap", "other"]), ("b", ["gap", "settled"])):
        kinds = ["conflict", "missing", "missing", "none"][: len(about)]
        write(
            tmp_path / "questions" / f"{ref}.json",
            [
                {"id": n, "question": "q", "answer": "a", "date": f"2026-{9 + n:02}-01"}
                for n in range(1, len(about) + 1)
            ],
        )
        labels = [
            {"id": n, "about": x, "kind": k, "gap": "", "why": ""}
            for n, (x, k) in enumerate(zip(about, kinds, strict=True), 1)
        ]
        write(tmp_path / "labels" / "claude-opus-5-6" / f"{ref}.json", labels)
        write(tmp_path / "labels" / "claude-sonnet-5-6" / f"{ref}.json", labels)
        for name, count in (("sonnet", 4), ("haiku", 3), ("blind", 2)):
            items = [{"id": i, "title": "", "evidence": [{"state": "found"}]} for i in range(1, count + 1)]
            write(tmp_path / "lists" / name / f"{ref}.json", {"items": items, "cost_usd": 1.5, "seconds": 60})
        for seed in (1, 2, 3):
            write(
                tmp_path / "scores" / "severity" / f"{ref}.{seed}.json",
                {str(i): {"severity": 10 * i} for i in range(1, 5)},
            )
            write(
                tmp_path / "scores" / "asked" / f"{ref}.{seed}.json",
                {str(i): {"chance": 100 - 10 * i} for i in range(1, 5)},
            )
            write(
                tmp_path / "scores" / "payer" / f"{ref}.{seed}.json",
                {
                    str(i): {"bucket": [4, 3, 1, 1][i - 1], "dollars": [1, 1, 100, 10_000][i - 1]}
                    for i in range(1, 5)
                },
            )

    write(tmp_path / "topics.json", {"a": {"1": "size", "2": "site", "3": "site"}, "b": {"1": "pay"}})

    def pair(kind, question, item, asks, names):
        return {"list": kind, "question": question, "item": item, "asks": asks, "names": names, "why": ""}

    write(
        tmp_path / "matches" / "a.json",
        [
            pair("sonnet", 1, 4, True, True),
            pair("sonnet", 1, 2, True, False),
            pair("sonnet", 2, 1, False, False),
            pair("sonnet", 4, 3, True, True),  # question 4 is not about a gap
            pair("blind", 2, 1, True, False),
            pair("haiku", 3, 2, True, True),
        ],
    )
    write(
        tmp_path / "matches" / "b.json", [pair("sonnet", 1, 1, True, True), pair("blind", 1, 2, True, False)]
    )
    return tmp_path


def test_coverage(study):
    done = [analyse.tender(t) for t in analyse.tenders_done()]
    c = analyse.coverage(done)
    assert (c["questions"], c["labels"]) == (6, {"gap": 4, "other": 1, "settled": 1})
    hits, named = c["gaps"]["hits"], c["gaps"]["named"]
    assert (hits["sonnet"], hits["haiku"], hits["blind"]) == (2, 1, 2)
    assert (hits["both"], hits["only_read"], hits["only_blind"], hits["neither"]) == (1, 1, 1, 1)
    assert (named["sonnet"], named["haiku"], named["blind"]) == (2, 1, 0)
    # Question a1 has two of four items, and two are drawn: 1 - (2/4)(1/3) = 5/6. Question b1 has one of four: 1/2.
    assert hits["read_cut"] == pytest.approx(5 / 6 + 1 / 2, abs=0.05)
    assert {k: v["questions"] for k, v in c["kinds"].items()} == {"conflict": 2, "missing": 2, "unclear": 0}
    assert c["items"] == {"sonnet": 8, "haiku": 6, "blind": 4}
    assert c["items_matched"] == 3
    assert {
        k: (v["questions"], v["hits"]["sonnet"], v["hits"]["blind"])
        for k, v in c["topics"].items()
        if v["questions"]
    } == {"size": (1, 1, 0), "site": (2, 0, 1), "pay": (1, 1, 1)}
    assert c["cost_usd"]["sonnet"] == 3.0
    # The first question of each tender was answered in October and the others later.
    assert {k: (v["questions"], v["hits"]["sonnet"]) for k, v in c["dates"].items()} == {
        "before": (2, 2),
        "after": (2, 0),
    }


def test_places(study):
    a, b = (analyse.tender(t) for t in analyse.tenders_done())
    assert a["rankings"]["written"] == [1, 2, 3, 4]
    assert a["rankings"]["severity"] == [4, 3, 2, 1]
    assert a["rankings"]["payer"] == [4, 3, 2, 1]  # bucket 1 with the larger sum first, bucket 4 last
    assert a["rankings"]["passes"] == [4, 3, 2, 1]  # only bucket 4 goes to the end, the rest goes by dollars
    assert a["rankings"]["asked"] == [1, 2, 3, 4]
    assert a["found"] == [1]
    assert {k: v[1] for k, v in a["places"].items()} == {
        "written": 2,
        "severity": 1,
        "payer": 1,
        "passes": 1,
        "dollars": 1,
        "asked": 2,
    }
    assert analyse.share([a, b], "written", 1) == 0.5  # b1 is raised by item 1, a1 by item 2
    assert analyse.share([a, b], "severity", 1) == 0.5
    assert analyse.by_chance([a, b], 1) == pytest.approx((2 / 4 + 1 / 4) / 2)


def test_a_gap_that_the_package_settles_is_none(study):
    write(study / "settled" / "a.json", {"2": {"same": True, "why": ""}, "3": {"same": False, "why": ""}})
    assert {q: v["about"] for q, v in analyse.final_labels("a").items()} == {
        1: "gap",
        2: "settled",
        3: "gap",
        4: "other",
    }
    assert analyse.labelled("a")[2]["about"] == "gap"


def test_quotes_that_only_the_recognition_can_read(study):
    cites = [
        ("a", "found"),
        ("b", "picture only"),
        ("c", "picture only"),
        ("d", "picture only"),
        ("", "seen"),
    ]
    evidence = [{"file": 1, "page": 2, "quote": q, "state": state} for q, state in cites]
    data = {"files": ["plans.pdf"], "items": [{"evidence": evidence[:2]}, {"evidence": evidence[2:]}]}
    page = {"file": "plans.pdf", "page": 2}
    rows = [
        {**page, "quote": "b", "read": 0.97},
        {**page, "quote": "c", "read": 0.4},
        {**page, "quote": "d", "read": 0.1, "elsewhere": 7},
    ]
    write(study / "ocr.json", {"a": rows})
    assert analyse.quotes("a", data) == {
        "found": 1,
        "recognized": 1,
        "picture only": 1,
        "other page": 1,
        "seen": 1,
    }


def test_labels_that_differ_need_a_decision(study):
    write(
        study / "labels" / "claude-sonnet-5-6" / "b.json",
        [
            {"id": 1, "about": "other", "kind": "none", "gap": ""},
            {"id": 2, "about": "settled", "kind": "none", "gap": ""},
        ],
    )
    with pytest.raises(ValueError, match="nobody has decided"):
        analyse.final_labels("b")
    write(
        study / "labels" / "decided" / "b.json",
        {"1": {"about": "later", "kind": "none", "gap": "", "why": ""}},
    )
    assert {q: v["about"] for q, v in analyse.final_labels("b").items()} == {1: "later", 2: "settled"}


def test_the_interval_holds_the_middle_and_is_the_same_every_time():
    draws = [{"x": v} for v in range(20)]
    mean = lambda rows: sum(r["x"] for r in rows) / len(rows)
    low, high = analyse.interval(draws, mean)
    assert (low, high) == analyse.interval(draws, mean)
    assert low < 9.5 < high
    # The spread of a mean of 20 such draws is 5.77 / sqrt(20) = 1.29, and 1.96 of those is 2.5 on either side.
    assert high - low == pytest.approx(5.05, abs=0.5)


def test_noise(study):
    assert analyse.noise() is None
    write(
        study / "open" / "a.json",
        [
            {"list": "sonnet", "state": "open"},
            {"list": "sonnet", "state": "answered"},
            {"list": "blind", "state": "idle"},
            {"list": "bidder", "state": "open"},
        ],
    )
    assert analyse.noise() == {
        "sonnet": {"drawn": 2, "open": 1, "answered": 1, "idle": 0},
        "blind": {"drawn": 1, "open": 0, "answered": 0, "idle": 1},
        "bidder": {"drawn": 1, "open": 1, "answered": 0, "idle": 0},
        "tenders": 1,
    }
