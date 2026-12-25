from qp.key import ASKED, covered, merge, skipped_numbers, sources

from .pdf import make_pdf


def test_the_ways_owners_number_questions():
    for line in ("Q1. Can the", " Q12 Please", "Question 3:", "Question: Is", "Q#4 what", "Q01.", "Q.  who"):
        assert ASKED.search(line), line
    for line in ("Qualified bidders", "See Section Q", "The question was", "10 mm"):
        assert not ASKED.search(line), line


def test_only_files_with_questions_count(tmp_path):
    make_pdf(tmp_path / "2026-06-01/Addendum 1.pdf", [(8.5, 11, ["Q1. Which pipe?", "A1. PVC."])])
    make_pdf(tmp_path / "2026-06-02/Revised drawing.pdf", [(8.5, 11, ["Detail 4"])])
    found = sources(tmp_path)
    assert [(d, n) for d, n, _ in found] == [("2026-06-01", "2026-06-01/Addendum 1.pdf")]


def test_a_question_that_comes_back_in_a_longer_table_is_kept_once():
    row = {"file": 1, "source": "a", "verbatim": True}
    rows = [
        {**row, "date": "2026-06-01", "answered": "2026-06-09", "question": "Which  pipe?", "answer": "PVC XFR", "number": "Q1"},
        {**row, "date": "2026-06-01", "answered": "2026-06-01", "question": "Which pipe?", "answer": "PVC", "number": "1"},
        {**row, "date": "2026-06-09", "answered": "2026-06-09", "question": "How deep?", "answer": "2 m", "number": "2"},
    ]  # fmt: skip
    kept = merge(rows)
    assert [(q["id"], q["date"], q["answered"], q["answer"]) for q in kept] == [
        (1, "2026-06-01", "2026-06-09", "PVC XFR"),
        (2, "2026-06-09", "2026-06-09", "2 m"),
    ]


def test_numbers_the_model_left_out_are_noticed():
    later = [
        ("2026-06-01", "a", "Q1. Pipe?\nA1. PVC"),
        ("2026-06-09", "b", "Q1. Pipe?\nA1.\nQ2 Depth?\nQuestion 3: Who?"),
    ]
    assert skipped_numbers(later, [{"number": "Q1"}]) == [(2, 2), (2, 3)]
    assert skipped_numbers(later, [{"number": "1"}, {"number": "Q02"}, {"number": "Question 3"}]) == []


def test_copied_wording_is_told_from_invented_wording():
    source = "thenewsanitarypipingshallmatchtheexistingpipingpage2of6andfittings"
    assert covered("The new sanitary piping shall match the existing piping and fittings", source) > 0.7
    assert covered("Copper piping is to be used everywhere in the building", source) < 0.2
    assert covered("piping", source) == 1.0
