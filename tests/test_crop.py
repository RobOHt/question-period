import pytest

from study.crop import turned


@pytest.mark.parametrize("turn", [0, 90, 180, 270])
def test_a_box_stays_on_the_words_when_the_page_is_turned(turn, tmp_path):
    """Draws a black square on a page, turns the page, and looks for the ink where the box says it is."""
    import pypdfium2 as pdfium

    from .pdf import make_pdf

    pdf = pdfium.PdfDocument(make_pdf(tmp_path / "a.pdf", [(8, 4, ["XXXXXXXX"])]))
    page = pdf[0]
    page.set_rotation(turn)
    text = page.get_textpage()
    wide, high = page.get_size()
    left, bottom, right, top = turned(text.get_rect(text.count_rects(0, 8) - 1), turn, wide, high)
    image = page.render(scale=2).to_pil().convert("L")
    inside = image.crop(
        (int(left * 2), int((high - top) * 2), int(right * 2) + 1, int((high - bottom) * 2) + 1)
    )
    ink = sum(image.histogram()[:128])
    assert ink > 100
    assert sum(inside.histogram()[:128]) == pytest.approx(ink, rel=0.05)
