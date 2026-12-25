"""Looks for the quotes that code could not check, because the letters on the sheet are drawn as lines.

Every sheet with such a quote is rendered in overlapping pieces and read with the text recognition of macOS. The
result says for each quote how much of it was read on the page that the model named. Needs a Mac with Xcode's tools.
"""

from __future__ import annotations

import difflib
import json
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pypdfium2

from qp.package import read, squash

from .analyse import DATA, load
from .run import WORK, save

READ = 0.9  # a quote counts as read when this share of its letters was recognized
# Letters that the recognition takes for one another in the lettering of drawings
ALIKE = str.maketrans({"o": "0", "i": "1", "l": "1", "s": "5", "b": "8", "z": "2", "g": "9", "q": "9"})


def plain(value: str) -> str:
    return squash(value.replace("ø", "o").replace("Ø", "o")).translate(ALIKE)


def share_read(quote: str, lines: list[str]) -> float:
    """How much of a quote stands in the lines that were read, counted in letters."""
    whole = plain(" ".join(lines))
    wanted = plain(quote)
    if not wanted or wanted in whole:
        return 1.0
    words = [w for w in map(plain, quote.split()) if w]
    there = {plain(w) for line in lines for w in line.split()}
    good = 0.0
    for w in words:
        if w in there or (len(w) >= 4 and w in whole):
            good += len(w)
        elif len(w) >= 4 and difflib.get_close_matches(w, there, 1, 0.8):
            good += 0.95 * len(w)
    return round(0.99 * good / max(1, sum(map(len, words))), 2)


def pieces(job: tuple[str, str, int, str]) -> tuple[tuple, list[str]]:
    """Renders one page at up to 200 dots per inch, cut so that small lettering stays readable."""
    ref, name, number, folder = job
    page = pypdfium2.PdfDocument(WORK / "files" / ref / "day1" / name)[number - 1]
    width, height = page.get_size()
    inches = max(width, height) / 72
    scale = min(200, 11_000 / inches) / 72
    n = 3 if inches > 20 else 2 if inches > 12 else 1
    lap, paths = 0.04, []
    for y in range(n):
        for x in range(n):
            x0, x1 = max(0, x / n - lap), min(1, (x + 1) / n + lap)
            y0, y1 = max(0, y / n - lap), min(1, (y + 1) / n + lap)
            path = Path(folder) / f"{ref}-{abs(hash(name))}-{number}-{y}{x}.png"
            crop = (x0 * width, (1 - y1) * height, (1 - x1) * width, y0 * height)
            page.render(scale=scale, crop=crop).to_pil().convert("L").save(path)
            paths.append(str(path))
    return job[:3], paths


def recognize(pages: list[tuple[str, str, int]]) -> dict[tuple, list[str]]:
    """The lines on every page. What was read once is kept in work/, because this takes a minute or two."""
    path = WORK / "ocr_lines.json"
    known = {tuple(key): lines for key, lines in (load(path) if path.exists() else [])}
    fresh = [page for page in pages if page not in known]
    if fresh:
        tool = WORK / "ocr"
        subprocess.run(["swiftc", "-O", Path(__file__).with_suffix(".swift"), "-o", tool], check=True)
        with tempfile.TemporaryDirectory() as folder:
            with ProcessPoolExecutor(8) as pool:
                made = dict(pool.map(pieces, [(*page, folder) for page in fresh]))
            names = Path(folder) / "list.txt"
            names.write_text("\n".join(p for paths in made.values() for p in paths))
            run = subprocess.run([tool, names], capture_output=True, text=True, check=True)
        read_in = {row["path"]: row["lines"] or [] for row in map(json.loads, run.stdout.splitlines())}
        known |= {page: [line for p in paths for line in read_in[p]] for page, paths in made.items()}
        save(path, [[list(key), lines] for key, lines in known.items()])
    return {page: known[page] for page in pages}


def main() -> None:
    wanted: dict[tuple, set[str]] = {}
    for t in load(DATA / "tenders.json"):
        data = load(DATA / "lists" / "sonnet" / f"{t['ref']}.json")
        for item in data["items"]:
            for e in item["evidence"]:
                if e["state"] == "picture only":
                    page = (t["ref"], data["files"][e["file"] - 1], e["page"])
                    wanted.setdefault(page, set()).add(e["quote"])
    lines = recognize(sorted(wanted))
    out: dict[str, list[dict]] = {}
    for (ref, name, number), quotes in sorted(wanted.items()):
        package = read(WORK / "files" / ref / "day1", WORK / "pages")
        for quote in sorted(quotes):
            row = {"file": name, "page": number, "quote": quote}
            row["read"] = share_read(quote, lines[(ref, name, number)])
            letters = squash(quote)
            if row["read"] < READ and len(letters) >= 12:
                # A sentence that stands in the text of another page was most likely quoted with the wrong number.
                file = package.files.index(name) + 1
                there = [p.number for p in package.pages if p.file == file and letters in squash(p.text)]
                if there:
                    row["elsewhere"] = there[0]
            out.setdefault(ref, []).append(row)
    save(DATA / "ocr.json", out)
    rows = [r for each in out.values() for r in each]
    good = sum(r["read"] >= READ for r in rows)
    wrong = sum("elsewhere" in r for r in rows)
    print(
        f"{len(wanted)} sheets, {len(rows)} quotes, {good} on the page that was named, {wrong} on another one"
    )


if __name__ == "__main__":
    main()
