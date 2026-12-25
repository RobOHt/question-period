import json

import pytest

from qp import cli


def test_a_csv_from_another_tool(tmp_path):
    path = tmp_path / "findings.csv"
    path.write_text(
        "\ufeffIssue,Priority,Description\nPipe size,High,No size given\nDoor,Low,\n", encoding="utf-8"
    )
    assert cli.read_list(path) == [
        {"id": 1, "title": "Pipe size", "detail": "No size given", "question": ""},
        {"id": 2, "title": "Door", "detail": "", "question": ""},
    ]


def test_a_csv_without_a_column_to_read_says_so(tmp_path):
    path = tmp_path / "findings.csv"
    path.write_text("a,b\n1,2\n")
    with pytest.raises(SystemExit, match="title, detail or question"):
        cli.read_list(path)


def test_only_gaps_of_a_key_are_graded(tmp_path):
    path = tmp_path / "key.json"
    path.write_text(
        json.dumps([{"id": 1, "question": "a", "about": "gap"}, {"id": 2, "question": "b", "about": "other"}])
    )
    assert [q["id"] for q in cli.read_key(path)] == [1]


def test_an_rfi_log_as_key(tmp_path):
    path = tmp_path / "log.csv"
    path.write_text("Question,Answer\nWhich pipe?,PVC\n,\n")
    assert cli.read_key(path) == [{"id": 1, "question": "Which pipe?", "answer": "PVC"}]


def test_grade_counts_from_the_first_item_that_raises_a_question(monkeypatch):
    verdicts = {1: {"why": "", "items": [30, 4]}, 2: {"why": "", "items": []}, 3: {"why": "", "items": [15]}}
    monkeypatch.setattr(cli, "match", lambda questions, items, model: (verdicts, 0.0))
    questions = [{"id": n, "question": f"question {n}", "answer": ""} for n in (1, 2, 3)]
    items = [{"id": n, "title": f"item {n}", "detail": "", "question": ""} for n in range(1, 51)]
    result = cli.grade(questions, items, model="none")
    assert (result["raised"], result["questions"], result["items"]) == (2, 3, 50)
    assert [r["place"] for r in result["rows"]] == [4, None, 15]
    assert result["within"][10]["list"] == pytest.approx(1 / 3)
    assert result["within"][20]["list"] == pytest.approx(2 / 3)
    assert result["within"][40]["random"] < 2 / 3
    words = cli.show(result, items)
    assert "2 of 3 questions are on the list of 50 items" in words
    assert "missed  question 2" in words
