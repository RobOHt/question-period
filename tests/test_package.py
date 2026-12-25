import math

import pytest

from qp.package import EDGE, TOKENS, Page, blocks, fit, read, render, squash, tiles
from qp.review import check

from .pdf import make_pdf


@pytest.fixture
def package(tmp_path):
    make_pdf(
        tmp_path / "specs.pdf",
        [
            (8.5, 11, ["SECTION 22 13 18 SANITARY WASTE AND VENT PIPING", "2.1 Piping shall be PVC"]),
            (8.5, 11, []),
        ],
    )
    make_pdf(tmp_path / "drawings.pdf", [(36, 24, ["NOTE 10 SEE DRAWING A05"]), (17, 11, ["DETAIL 3"])])
    return read(tmp_path)


def test_files_are_numbered_in_a_fixed_order(package):
    assert package.files == ("drawings.pdf", "specs.pdf")
    assert [(p.file, p.number) for p in package.pages] == [(1, 1), (1, 2), (2, 1), (2, 2)]


def test_a_large_page_is_a_sheet_and_a_letter_page_is_not(package):
    assert [(p.width, p.height) for p in package.sheets] == [(36, 24), (17, 11)]
    assert len(package.text_pages) == 2


def test_reading_twice_uses_the_cache_and_gives_the_same(package, tmp_path):
    cache = tmp_path / "cache"
    folder = package.folder
    assert read(folder, cache).pages == read(folder, cache).pages == package.pages
    assert len(list(cache.glob("*.json"))) == 1


def test_a_file_that_is_no_pdf_is_left_out(tmp_path):
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    make_pdf(tmp_path / "fine.pdf", [(8.5, 11, ["hello"])])
    assert read(tmp_path).files == ("fine.pdf",)


@pytest.mark.parametrize("shape", [(36, 24), (47, 33), (24, 36), (18.7, 12.5), (8.5, 11), (56, 27)])
def test_no_picture_is_larger_than_the_models_read(shape):
    w, h = fit(*shape)
    assert max(w, h) <= EDGE
    assert math.ceil(w / 28) * math.ceil(h / 28) <= TOKENS
    assert w / h == pytest.approx(shape[0] / shape[1], rel=0.01)


def test_a_large_sheet_without_text_is_cut_in_four_and_the_four_cover_it():
    cut = tiles(Page(1, 1, 36, 24, "A05"))
    assert len(cut) == 4
    for x in range(20):
        for y in range(20):
            point = (x / 19, y / 19)
            assert any(a <= point[0] <= c and b <= point[1] <= d for a, b, c, d in cut)


def test_a_sheet_with_its_text_or_a_small_one_stays_whole():
    assert len(tiles(Page(1, 1, 36, 24, "word " * 300))) == 1
    assert len(tiles(Page(1, 1, 17, 11, ""))) == 1


def test_tiles_show_the_part_they_say(package, tmp_path):
    from PIL import Image

    page = package.sheets[0]  # its only words are at the top left
    ink = []
    for box in tiles(page):
        picture = Image.open(render(package, page, box, tmp_path / "pictures")).convert("L")
        ink.append(sum(picture.histogram()[:128]))
    assert ink[0] > 0
    assert ink[1:] == [0, 0, 0]


def test_every_page_reaches_the_model_once(package):
    words = "\n".join(t for t, _, _ in blocks(package))
    assert words.count("<sheet n=") == 2
    assert words.count("<page n=") == 2
    shown = [(p.file, p.number) for _, p, _ in blocks(package) if p]
    assert shown.count((1, 1)) == 4  # four tiles
    assert shown.count((1, 2)) == 1
    assert shown.count((2, 1)) == 0  # has text
    assert shown.count((2, 2)) == 1  # a blank text page is shown, it may be a scan


def test_squash_ignores_layout_but_not_numbers():
    assert squash("Stain-\nless  Steel, “Type 316”") == squash("stainless steel type 316")
    assert squash("600 mm") != squash("1200 mm")


@pytest.mark.parametrize(
    ("cite", "state"),
    [
        ({"file": 2, "page": 1, "quote": "Piping shall be  PVC"}, "found"),
        ({"file": 2, "page": 1, "quote": ""}, "seen"),
        ({"file": 2, "page": 9, "quote": "x"}, "no such page"),
        ({"file": 3, "page": 1, "quote": "x"}, "no such page"),
        ({"file": 1, "page": 1, "quote": "drawn, not typed"}, "picture only"),
    ],
)
def test_quotes_are_looked_up_on_the_page_they_name(package, cite, state):
    assert check(package, [cite])[0]["state"] == state


def test_a_quote_that_is_not_on_a_page_full_of_text_is_called_out(tmp_path):
    make_pdf(
        tmp_path / "a.pdf",
        [(8.5, 11, ["lorem ipsum dolor sit amet consectetur"] * 40), (8.5, 11, ["steel door"])],
    )
    package = read(tmp_path)
    states = [
        check(package, [{"file": 1, "page": 1, "quote": q}])[0]["state"]
        for q in ("steel door", "wooden door", "amet, dolor; ipsum")
    ]
    assert states == ["other page", "not found", "in pieces"]


def test_many_threads_can_read_and_draw_at_once(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    for n in range(6):
        make_pdf(tmp_path / str(n) / "a.pdf", [(17, 11, [f"sheet {n}"])] * 8)

    def work(n):
        package = read(tmp_path / str(n % 6))
        return [render(package, p, (0, 0, 1, 1), tmp_path / f"out{n}").stat().st_size for p in package.pages]

    with ThreadPoolExecutor(8) as pool:
        assert all(all(size > 0 for size in sizes) for sizes in pool.map(work, range(12)))


def test_a_scan_is_kept_as_a_photograph(tmp_path, monkeypatch):
    from qp import package as module

    monkeypatch.setattr(module, "HEAVY", 100)
    make_pdf(tmp_path / "a.pdf", [(17, 11, ["a scanned sheet"])])
    package = read(tmp_path)
    first = render(package, package.pages[0], (0, 0, 1, 1), tmp_path / "out")
    assert first.suffix == ".jpg"
    assert render(package, package.pages[0], (0, 0, 1, 1), tmp_path / "out") == first
