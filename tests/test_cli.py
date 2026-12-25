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


def test_a_csv_from_an_old_excel(tmp_path):
    path = tmp_path / "findings.csv"
    path.write_bytes("Titre;Title;Question\nPorte;Door, type é;Which door?\n".encode("cp1252"))
    assert cli.read_list(path) == [
        {"id": 1, "title": "Door, type é", "detail": "", "question": "Which door?"}
    ]


@pytest.mark.parametrize("words", ["[]", "{}", '{"items": []}', '["a"]', "not json"])
def test_a_json_file_without_items_says_so(tmp_path, words):
    path = tmp_path / "list.json"
    path.write_text(words)
    with pytest.raises(SystemExit, match="list.json"):
        cli.read_list(path)


def test_an_empty_csv_and_a_missing_file_say_so(tmp_path):
    empty, key = tmp_path / "empty.csv", tmp_path / "key.csv"
    empty.write_text("title\n")
    key.write_text("question\nWhich pipe?\n")
    with pytest.raises(SystemExit, match="at least one row"):
        cli.main(["grade", str(key), str(empty)])
    with pytest.raises(SystemExit, match="there is no"):
        cli.main(["grade", str(key), str(tmp_path / "nothing.csv")])


def test_a_key_does_not_need_answers(tmp_path):
    path = tmp_path / "key.json"
    path.write_text(json.dumps([{"question": "Which pipe?"}, {"id": 7, "question": "b", "answer": None}]))
    assert [(q["id"], q["answer"]) for q in cli.read_key(path)] == [(1, ""), (7, "")]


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


def test_grade_keeps_what_the_second_look_keeps(monkeypatch):
    runs = {1: {1: [30, 4], 2: [], 3: [15]}, 2: {1: [4], 2: [9], 3: []}}
    monkeypatch.setattr(
        cli,
        "match",
        lambda questions, items, model, seed: (
            {q: {"why": "", "items": i} for q, i in runs[seed].items()},
            0.1,
        ),
    )
    seen = []

    def second(pairs, model):
        seen.extend((q["id"], i["id"]) for q, i in pairs)
        said = {(1, 4): (True, False), (1, 30): (True, True), (2, 9): (False, False), (3, 15): (True, True)}
        return [dict(zip(("asks", "names"), said[p], strict=True), why="") for p in seen], 0.2

    monkeypatch.setattr(cli, "hold", second)
    questions = [{"id": n, "question": f"question {n}", "answer": ""} for n in (1, 2, 3)]
    items = [{"id": n, "title": f"item {n}", "detail": "", "question": ""} for n in range(1, 51)]
    result = cli.grade(questions, items, model="none", second="none")
    assert seen == [(1, 4), (1, 30), (2, 9), (3, 15)]
    assert (result["asks"]["raised"], result["names"]["raised"]) == (2, 2)
    assert [(r["asks"], r["names"]) for r in result["rows"]] == [(4, 30), (None, None), (15, 15)]
    assert result["asks"]["within"][10]["list"] == pytest.approx(1 / 3)
    assert result["names"]["within"][10]["list"] == 0
    assert result["names"]["within"][20]["list"] == pytest.approx(1 / 3)
    assert result["cost_usd"] == pytest.approx(0.4)
    words = cli.show(result, items)
    assert "2 of 3 questions are on the list of 50 items with what is wrong" in words
    assert "missed  question 2" in words
    assert "item 30" in words


def test_a_list_that_raises_nothing_is_graded_too(monkeypatch):
    monkeypatch.setattr(cli, "match", lambda q, i, model, seed: ({1: {"why": "", "items": []}}, 0.0))
    result = cli.grade(
        [{"id": 1, "question": "a", "answer": ""}], [{"id": 1, "title": "b"}], model="", second=""
    )
    assert result["asks"]["raised"] == result["names"]["raised"] == 0
