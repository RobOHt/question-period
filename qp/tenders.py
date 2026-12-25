"""Keeps apart what a tender published first and what came later.

Every file on a CanadaBuys notice page carries the date it was added. The files of the first day are
the package as bidders got it. Everything after that is an answer, a correction or an extension.

Nothing here downloads anything. The site's robots.txt asks automated tools to stay out, so save the
notice page and its files by hand.
"""

from __future__ import annotations

import html
import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class File:
    url: str
    name: str
    language: str
    added: str  # ISO date

    @property
    def english(self) -> bool:
        return self.language != "FR"


@dataclass(frozen=True)
class Tender:
    ref: str
    title: str
    owner: str
    issued: str
    closes: str
    files: tuple[File, ...]

    def package(self) -> list[File]:
        """The English files that were there on the first day."""
        return [f for f in self.files if f.added == self.issued and f.english]

    def later(self) -> list[File]:
        return sorted((f for f in self.files if f.added > self.issued and f.english), key=lambda f: f.added)

    def as_dict(self) -> dict:
        return asdict(self)


def _plain(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", markup))).strip()


def parse_notice(ref: str, page: str) -> Tender:
    """Reads a saved notice page."""
    files = []
    for row in re.findall(r'<tr class="doc--displayed.*?</tr>', page, re.DOTALL):
        link = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', row, re.DOTALL)
        if not link:
            continue

        def cell(name: str, row: str = row) -> str:
            found = re.search(rf'<td class="field-{name}[^>]*>(.*?)</td>', row, re.DOTALL)
            return _plain(found[1]) if found else ""

        files.append(
            File(
                html.unescape(link[1]),
                _plain(link[2]),
                cell("language"),
                cell("date_added").replace("/", "-"),
            )
        )
    if not files:
        raise ValueError(f"{ref} lists no files")
    words = _plain(page)
    title = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.DOTALL)
    closing = re.search(r"Closing date and time.{0,40}?(\d{4})/(\d\d)/(\d\d)", words)
    owner = re.search(r"Contracting organization Organization (.*?) Address", words)
    return Tender(
        ref=ref,
        title=_plain(title[1]) if title else ref,
        owner=re.sub(r"\s*\([A-Z]+ ?\)$", "", owner[1]).strip() if owner else "",
        issued=min(f.added for f in files),
        closes="-".join(closing.groups()) if closing else "",
        files=tuple(files),
    )


def safe_name(file: File) -> str:
    """The name a file is kept under on disk."""
    suffix = Path(file.url.split("?")[0]).suffix.lower()
    name = re.sub(r"[^\w.\- ()&]", "_", file.name)[:120]
    return name if name.lower().endswith(suffix) else name + suffix
