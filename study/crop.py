"""Cuts a small piece out of a page and marks the quoted words, the way an estimator would.

python study/crop.py cb-485-10790832 2 4 "SPARE PARTS" --around 6 3 --out web/crops/x.webp
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageDraw

from qp.package import PDFIUM, read

WORK = Path(__file__).resolve().parent.parent / "work"
YELLOW = (255, 227, 77)


def turned(box: tuple[float, float, float, float], turn: int, wide: float, high: float) -> tuple[float, ...]:
    """Text boxes are given for the page as it is stored. This gives them for the page as it is shown.

    `wide` and `high` are the size of the page as shown.
    """
    left, bottom, right, top = box
    if turn == 90:
        return bottom, high - right, top, high - left
    if turn == 180:
        return wide - right, high - top, wide - left, high - bottom
    if turn == 270:
        return wide - top, left, wide - bottom, right
    return box


def places(sheet, words: str) -> list[tuple[float, ...]]:
    """Boxes around the words in points, one for each line they run over."""
    page = sheet.get_textpage()
    found = page.search(words, match_case=False).get_next()
    if not found:
        return []
    start, count = found
    wide, high = sheet.get_size()
    return [
        turned(page.get_rect(i), sheet.get_rotation(), wide, high)
        for i in range(page.count_rects(start, count))
    ]


def crop(
    ref: str,
    file: int,
    number: int,
    words: list[str],
    *,
    around: tuple[float, float] | None = None,
    box: tuple[float, float, float, float] | None = None,
    marks: list[tuple[float, float, float, float]] = (),
    width: int = 1200,
    stage: str = "day1",
) -> Image.Image:
    """`around` is inches left and right, above and below the words. `box` and `marks` are fractions of the page."""
    package = read(WORK / "files" / ref / stage, WORK / "pages")
    with PDFIUM:
        pdf = pdfium.PdfDocument(package.folder / package.files[file - 1])
        sheet = pdf[number - 1]
        wide, high = sheet.get_size()
        rects = [r for w in words for r in places(sheet, w)]
        if words and not rects:
            raise SystemExit(f"{words} is not in the text of file {file} page {number}")
        rects += [(a * wide, (1 - d) * high, c * wide, (1 - b) * high) for a, b, c, d in marks]
        if box:
            left, top, right, bottom = box[0] * wide, (1 - box[1]) * high, box[2] * wide, (1 - box[3]) * high
        else:
            across, up = (v * 72 for v in around or (2.5, 1.2))
            left, right = min(r[0] for r in rects) - across, max(r[2] for r in rects) + across
            bottom, top = min(r[1] for r in rects) - up, max(r[3] for r in rects) + up
            left, right, bottom, top = max(0, left), min(wide, right), max(0, bottom), min(high, top)
        scale = width / (right - left)
        picture = (
            sheet.render(scale=scale, crop=(left, bottom, wide - right, high - top)).to_pil().convert("RGB")
        )
        sheet.close()
        pdf.close()
    ink = Image.new("RGB", picture.size, "white")
    pen = ImageDraw.Draw(ink)
    for a, b, c, d in rects:
        pad = 1.6
        pen.rectangle(
            [
                (a - left - pad) * scale,
                (top - d - pad) * scale,
                (c - left + pad) * scale,
                (top - b + pad) * scale,
            ],
            fill=YELLOW,
        )
    return ImageChops.multiply(picture, ink)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("ref")
    parser.add_argument("file", type=int)
    parser.add_argument("page", type=int)
    parser.add_argument("words", nargs="*")
    parser.add_argument("--around", nargs=2, type=float)
    parser.add_argument("--box", nargs=4, type=float)
    parser.add_argument("--mark", nargs=4, type=float, action="append", default=[])
    parser.add_argument("--width", type=int, default=1200)
    parser.add_argument("--stage", default="day1")
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    image = crop(
        a.ref, a.file, a.page, a.words, around=a.around, box=a.box, marks=a.mark, width=a.width, stage=a.stage
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(a.out, quality=84)
    print(a.out, image.size, a.out.stat().st_size // 1000, "KB")
