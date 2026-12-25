"""Writes the files the page reads, one small one for the front and one for each tender. Calls no model."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from qp.order import ORDERS

from .analyse import DATA, LISTS, by_chance, final_labels, load, raised, scores, share, tender

WEB = DATA.parent / "web" / "data"


def address(tender: dict, name: str) -> str | None:
    """The original file on CanadaBuys. The copy on disk can differ in spaces and signs."""

    def plain(value: str) -> str:
        return re.sub(r"[^a-z0-9]", "", value.lower())

    wanted = plain(Path(name).name)
    return next(
        (
            f["url"]
            for f in tender["package"]
            if plain(f["name"])[:80] == wanted[: len(plain(f["name"])[:80])]
        ),
        None,
    )


def tender_file(row: dict) -> dict:
    ref = row["ref"]
    labels, hits = final_labels(ref), raised(ref)
    data = load(DATA / "lists" / "sonnet" / f"{ref}.json")
    rated = scores(ref, data["items"])
    asked_by: dict[int, list[int]] = {}
    for q, items in hits["sonnet"].items():
        if labels[q]["about"] == "gap":
            for i in items:
                asked_by.setdefault(i, []).append(q)
    ranks = {
        name: {
            i["id"]: n
            for n, i in enumerate(sorted(data["items"], key=lambda i, key=key: key(rated[i["id"]])), 1)
        }
        for name, key in ORDERS.items()
    }
    return {
        **{
            k: row[k]
            for k in ("ref", "round", "title", "owner", "issued", "closes", "notice", "sheets", "text_pages")
        },
        "files": [{"name": Path(n).name, "url": address(row, n)} for n in data["files"]],
        "answers": {f["name"]: f["url"] for f in row["answers"]},
        "items": [
            {
                "id": i["id"],
                "title": i["title"],
                "detail": i["detail"],
                "question": i["question"],
                "kind": i["kind"],
                "trade": i["trade"],
                "evidence": [[e["file"], e["page"], e["quote"], e["state"]] for e in i["evidence"]],
                "rank": {name: ranks[name][i["id"]] for name in ORDERS},
                "bucket": rated[i["id"]]["bucket"],
                "asked": sorted(asked_by.get(i["id"], [])),
            }
            for i in data["items"]
        ],
        "questions": [
            {
                "id": q["id"],
                "number": q["number"],
                "date": q["date"],
                "source": q["source"],
                "question": q["question"],
                "answer": q["answer"],
                "about": labels[q["id"]]["about"],
                "kind": labels[q["id"]]["kind"],
                "gap": labels[q["id"]]["gap"],
                "read": hits["sonnet"].get(q["id"], []),
                "blind": bool(hits["blind"].get(q["id"])),
            }
            for q in load(DATA / "questions" / f"{ref}.json")
        ],
    }


def key_file(ref: str) -> list[dict]:
    """The questions with their final labels, in the form that `qp grade` reads."""
    labels = final_labels(ref)
    return [
        {**q, **{k: labels[q["id"]][k] for k in ("about", "kind", "gap")}}
        for q in load(DATA / "questions" / f"{ref}.json")
    ]


def key_facts(results: dict) -> dict:
    """What became of the labels and of the citations."""
    refs = [t["ref"] for t in results["each"]]
    pairs = [
        (
            load(DATA / "labels" / "claude-sonnet-5-6" / f"{ref}.json"),
            load(DATA / "labels" / "claude-opus-5-6" / f"{ref}.json"),
        )
        for ref in refs
    ]
    c = results["coverage"]["all"]
    quotes = Counter(c["quotes"])
    text = quotes["found"] + quotes["in pieces"]
    return {
        "questions": c["questions"],
        "agreed": sum(a["about"] == b["about"] for one, two in pairs for a, b in zip(one, two, strict=True)),
        "settled": sum(v["by"] == "package" for ref in refs for v in final_labels(ref).values()),
        "cites": sum(quotes.values()),
        "text": text,
        "recognized": quotes["recognized"],
        "elsewhere": quotes["other page"],
        "unread": quotes["picture only"],
        "missing": quotes["not found"] + quotes["no such page"],
        "seen": quotes["seen"],
    }


def main() -> None:
    WEB.mkdir(parents=True, exist_ok=True)
    (DATA / "keys").mkdir(exist_ok=True)
    for row in load(DATA / "tenders.json"):
        path = DATA / "keys" / f"{row['ref']}.json"
        path.write_text(json.dumps(key_file(row["ref"]), indent=1, ensure_ascii=False) + "\n")
    results = load(DATA / "results.json")
    done = {t["ref"] for t in results["each"]}
    front = []
    for row in load(DATA / "tenders.json"):
        if row["ref"] not in done:
            continue
        full = tender_file(row)
        (WEB / f"{row['ref']}.json").write_text(json.dumps(full, ensure_ascii=False, separators=(",", ":")))
        front.append(
            {
                **{
                    k: row[k]
                    for k in ("ref", "round", "title", "owner", "issued", "closes", "sheets", "text_pages")
                },
                "questions": len(full["questions"]),
                "gaps": sum(q["about"] == "gap" for q in full["questions"]),
                "read": sum(q["about"] == "gap" and bool(q["read"]) for q in full["questions"]),
                "blind": sum(q["about"] == "gap" and q["blind"] for q in full["questions"]),
                "items": len(full["items"]),
                "marks": {
                    name: sorted(i["rank"][name] for i in full["items"] if i["asked"]) for name in ORDERS
                },
            }
        )
    each = [tender(row) for row in load(DATA / "tenders.json") if row["ref"] in done]
    curves = {name: [round(share(each, name, k), 4) for k in range(61)] for name in ORDERS}
    curves["random"] = [round(by_chance(each, k), 4) for k in range(61)]
    (WEB / "front.json").write_text(
        json.dumps(
            {
                "tenders": front,
                "curves": curves,
                **{k: results[k] for k in ("coverage", "orders", "noise")},
                "lists": LISTS,
                "key": key_facts(results),
                "words": load(DATA / "words.json"),
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )
    print(len(front), "tenders,", round(sum(p.stat().st_size for p in WEB.glob("*.json")) / 1e6, 2), "MB")


if __name__ == "__main__":
    main()
