import pytest

from study.ocr import share_read

LINES = ["PROVIDE EPOXY COUNTERT0P.", "300ø DUCT", "SEE DETAIL 4/A2"]


@pytest.mark.parametrize(
    ("quote", "share"),
    [
        ("Provide epoxy countertop", 1.0),  # the recognition took an O for a zero
        ("duct 300ø", 0.99),  # all words, in another order
        ("Provide epoxy backsplash", 0.99 * 12 / 22),  # 12 of 22 letters
        ("stainless steel", 0.0),
    ],
)
def test_share_of_a_quote_that_was_read(quote, share):
    assert share_read(quote, LINES) == pytest.approx(share, abs=0.02)
