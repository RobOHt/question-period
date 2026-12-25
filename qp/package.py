"""Turns a folder of tender PDFs into something a model can read.

Text pages go in as text. Drawing sheets go in as pictures, together with whatever text the file
holds. A sheet whose words are only lines on the page is cut into tiles so that small notes stay legible.
"""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import threading
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

import pypdfium2 as pdfium

SHEET_INCHES = 16.5  # a page with a longer side than this is a drawing sheet
RICH_TEXT = 1000  # printed characters that make a second look at the small print unnecessary
EDGE = 2000  # longest edge of a picture in pixels, a little under what the models can read
TOKENS = 4784  # most tokens one picture can cost
LEGIBLE_DPI = 86  # below this the notes on a sheet can no longer be read
HEAVY = 400_000  # bytes, since a request with too many of them loses pictures on the way
PLENTY_DPI = 150  # above this a page gets larger and not clearer

# PDFium brings the whole process down, without a word, when two threads are in it at once.
PDFIUM = threading.Lock()


@dataclass(frozen=True)
class Page:
    file: int
    number: int
    width: float  # inches
    height: float
    text: str

    @property
    def is_sheet(self) -> bool:
        return max(self.width, self.height) >= SHEET_INCHES

    @property
    def printed(self) -> int:
        return len(re.sub(r"\s", "", self.text))


@dataclass(frozen=True)
class Package:
    folder: Path
    files: tuple[str, ...]
    pages: tuple[Page, ...]

    @property
    def sheets(self) -> list[Page]:
        return [p for p in self.pages if p.is_sheet]

    @property
    def text_pages(self) -> list[Page]:
        return [p for p in self.pages if not p.is_sheet]

    def page(self, file: int, number: int) -> Page | None:
        return next((p for p in self.pages if p.file == file and p.number == number), None)


def tidy(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u0000", "").replace("\ufffe", "-")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def read(folder: Path, cache: Path | None = None) -> Package:
    """Reads every PDF below the folder. Files that cannot be opened are left out and named in the error log."""
    paths = sorted(p for p in folder.rglob("*") if p.suffix.lower() == ".pdf")
    kept = None
    if cache:
        stamp = hashlib.sha256("".join(f"{p.name}{p.stat().st_size}" for p in paths).encode()).hexdigest()[
            :16
        ]
        kept = cache / f"{stamp}.json"
        if kept.exists():
            data = json.loads(kept.read_text())
            return Package(folder, tuple(data["files"]), tuple(Page(**p) for p in data["pages"]))
    files, pages = [], []
    for path in paths:
        with PDFIUM:
            try:
                pdf = pdfium.PdfDocument(path)
            except pdfium.PdfiumError:
                continue
            files.append(str(path.relative_to(folder)))
            for i in range(len(pdf)):
                sheet = pdf[i]
                width, height = sheet.get_size()
                words = sheet.get_textpage().get_text_range() or ""
                pages.append(
                    Page(len(files), i + 1, round(width / 72, 1), round(height / 72, 1), tidy(words))
                )
                sheet.close()
            pdf.close()
    if kept:
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps({"files": files, "pages": [asdict(p) for p in pages]}))
    return Package(folder, tuple(files), tuple(pages))


def fit(width: float, height: float) -> tuple[int, int]:
    """The largest picture of this shape, in inches, that the models read without shrinking it."""
    scale = min(EDGE / max(width, height), PLENTY_DPI)
    while True:
        w, h = int(width * scale), int(height * scale)
        if math.ceil(w / 28) * math.ceil(h / 28) <= TOKENS:
            return w, h
        scale *= 0.995


def tiles(page: Page) -> list[tuple[float, float, float, float]]:
    """How a sheet is cut up, as fractions of its width and height."""
    whole = (0.0, 0.0, 1.0, 1.0)
    dpi = fit(page.width, page.height)[0] / page.width
    if dpi >= LEGIBLE_DPI or page.printed >= RICH_TEXT:
        return [whole]
    lap = 0.02
    return [
        (max(0, x / 2 - lap), max(0, y / 2 - lap), min(1, (x + 1) / 2 + lap), min(1, (y + 1) / 2 + lap))
        for y in range(2)
        for x in range(2)
    ]


def render(package: Package, page: Page, box: tuple[float, float, float, float], folder: Path) -> Path:
    """Draws one tile of a page and keeps it on disk."""
    name = hashlib.sha256(
        f"{package.files[page.file - 1]}|{page.number}|{box}|{page.width}|{EDGE}".encode()
    ).hexdigest()[:20]
    path = folder / f"{name}.png"
    for known in (path, path.with_suffix(".jpg")):
        if known.exists():
            return known
    folder.mkdir(parents=True, exist_ok=True)
    x0, y0, x1, y1 = box
    width, height = fit((x1 - x0) * page.width, (y1 - y0) * page.height)
    with PDFIUM:
        pdf = pdfium.PdfDocument(package.folder / package.files[page.file - 1])
        sheet = pdf[page.number - 1]
        points_wide, points_high = sheet.get_size()
        crop = (x0 * points_wide, (1 - y1) * points_high, (1 - x1) * points_wide, y0 * points_high)
        picture = sheet.render(scale=width / ((x1 - x0) * points_wide), crop=crop).to_pil().convert("L")
        sheet.close()
        pdf.close()
    picture = picture.resize((width, height))
    buffer = io.BytesIO()
    picture.quantize(16).save(buffer, "PNG", optimize=True)
    if buffer.tell() > HEAVY:  # a scan, which is smaller as a photograph
        path, buffer = path.with_suffix(".jpg"), io.BytesIO()
        picture.save(buffer, "JPEG", quality=70, optimize=True)
    part = path.with_suffix(f".{os.getpid()}.part")
    part.write_bytes(buffer.getvalue())
    part.rename(path)
    return path


def squash(text: str) -> str:
    """Only letters and digits, so that line breaks, hyphens and curly quotes do not matter."""
    text = text.lower().replace("ﬁ", "fi").replace("ﬂ", "fl").replace("ﬀ", "ff").replace("ﬃ", "ffi")
    return re.sub(r"[\W_]+", "", text)


def blocks(package: Package) -> Iterator[tuple[str, Page | None, tuple | None]]:
    """The package in reading order. Yields text, or a page and the tile to show."""
    for index, name in enumerate(package.files, 1):
        yield f'<file id="{index}" name="{name}">', None, None
        words = []
        for page in (p for p in package.pages if p.file == index):
            blank = not page.is_sheet and page.printed < 40
            if not page.is_sheet and not blank:
                words.append(f'<page n="{page.number}">\n{page.text}\n</page>')
                continue
            if words:
                yield "\n".join(words), None, None
                words = []
            kind = "page" if blank else "sheet"
            cut = tiles(page)
            note = (
                " Shown below in four overlapping quarters, top left, top right, bottom left, bottom right."
            )
            yield (
                (
                    f'<{kind} n="{page.number}" size="{page.width:g} x {page.height:g} in">\n'
                    f"{page.text}\n</{kind}>{note if len(cut) > 1 else ''}"
                ),
                None,
                None,
            )
            for box in cut:
                yield "", page, box
        if words:
            yield "\n".join(words), None, None
        yield "</file>", None, None
