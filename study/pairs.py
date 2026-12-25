"""Builds the pairs at the top of the page. Every word comes from the data, only the cut of each picture is chosen here."""

from __future__ import annotations

import json

from .analyse import DATA, final_labels, load, raised
from .crop import crop
from .publish import WEB, address

# tender, question, item, and the pieces of the package to show
PAIRS = load(DATA / "pairs.json")
CROPS = WEB.parent / "crops"


def build(entry: dict) -> dict:
    ref = entry["ref"]
    row = next(t for t in load(DATA / "tenders.json") if t["ref"] == ref)
    question = next(q for q in load(DATA / "questions" / f"{ref}.json") if q["id"] == entry["question"])
    data = load(DATA / "lists" / "sonnet" / f"{ref}.json")
    item = next(i for i in data["items"] if i["id"] == entry["item"])
    if item["id"] not in raised(ref)["sonnet"].get(question["id"], []):
        raise SystemExit(f"{ref}: item {item['id']} is no confirmed match for question {question['id']}")
    if final_labels(ref)[question["id"]]["about"] != "gap":
        raise SystemExit(f"{ref}: question {question['id']} is not about a gap")
    crops = []
    for n, piece in enumerate(entry["crops"], 1):
        cut = {k: piece[k] for k in ("around", "box", "marks", "width") if k in piece}
        picture = crop(ref, piece["file"], piece["page"], piece.get("words", []), **cut)
        name = f"{ref}-{question['id']}-{n}.webp"
        CROPS.mkdir(parents=True, exist_ok=True)
        picture.save(CROPS / name, quality=82, method=6)
        crops.append(
            {
                "file": name,
                "width": picture.width,
                "height": picture.height,
                "caption": piece["caption"],
                "alt": piece["alt"],
                "url": f"{address(row, data['files'][piece['file'] - 1])}#page={piece['page']}",
            }
        )
    answers = {f["name"]: f["url"] for f in row["answers"]}
    return {
        "ref": ref,
        "tender": row["title"].replace(" ,", ",").rstrip("."),
        "owner": row["owner"],
        "issued": row["issued"],
        "answered": question["date"],
        "title": item["title"],
        "detail": item["detail"],
        "question": question["question"],
        "answer": question["answer"],
        "source": answers[question["source"]],
        "crops": crops,
    }


def main() -> None:
    pairs = [build(entry) for entry in PAIRS]
    (WEB / "pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, separators=(",", ":")))
    size = sum(p.stat().st_size for p in CROPS.glob("*.webp"))
    print(len(pairs), "pairs,", size // 1000, "KB of pictures")


if __name__ == "__main__":
    main()
