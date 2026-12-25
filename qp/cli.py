"""The command line.

qp review package/ -o list.json          read a tender package and list what to ask
qp key addenda/ --title "..." -o key.json    copy the bidders' questions out of the addenda and label them
qp grade key.json findings.csv           see how many of them a list raised, and how far down
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

from .key import extract, label, sources
from .match import hold, match
from .order import expected_at_random, reached, share_within
from .package import read
from .review import review

MODEL = "claude-sonnet-5-6"
SECOND = "claude-opus-5-6"
TITLES = ("title", "name", "issue", "finding", "summary", "subject")
DETAILS = ("detail", "details", "description", "body", "text")
ASKS = ("question", "rfi", "suggested question")


def read_json(path: Path) -> list[dict]:
    """The rows of a JSON file, which is either a list or an object that holds one under `items`."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"{path} is not valid JSON ({error})") from None
    rows = data.get("items") if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise SystemExit(f"{path} holds no list of items")
    return rows


def read_table(path: Path) -> list[dict[str, str]]:
    """The rows of a CSV, with the column names in small letters. Excel likes semicolons and older encodings."""
    raw = path.read_bytes()
    try:
        words = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        words = raw.decode("cp1252", errors="replace")
    head = words.split("\n", 1)[0]
    mark = max(",;\t", key=head.count)
    rows = csv.DictReader(io.StringIO(words, newline=""), delimiter=mark)
    return [
        {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if isinstance(v, str)}
        for row in rows
    ]


def read_list(path: Path) -> list[dict]:
    """A list from this tool, or a CSV from any other, best item first."""
    if path.suffix.lower() == ".json":
        return [{**row, "id": n} for n, row in enumerate(read_json(path), 1)]

    def pick(row: dict, names: tuple[str, ...]) -> str:
        return next((row[n] for n in names if row.get(n)), "")

    items = [
        {"id": n, "title": pick(r, TITLES), "detail": pick(r, DETAILS), "question": pick(r, ASKS)}
        for n, r in enumerate(read_table(path), 1)
    ]
    if not any(i["title"] or i["detail"] or i["question"] for i in items):
        raise SystemExit(f"{path} needs a column called title, detail or question, and at least one row")
    return items


def read_key(path: Path) -> list[dict]:
    """A key from this tool, or a CSV with the columns question and answer, such as the RFI log of a closed job."""
    if path.suffix.lower() == ".json":
        rows = [q for q in read_json(path) if q.get("about", "gap") == "gap"]
    else:
        rows = read_table(path)
    asked = [
        {**r, "id": r.get("id", n), "question": r["question"], "answer": r.get("answer") or ""}
        for n, r in enumerate(rows, 1)
        if r.get("question")
    ]
    if not asked:
        raise SystemExit(
            f"{path} holds no question. It needs a column called question, and answer if you have it"
        )
    return asked


def grade(questions: list[dict], items: list[dict], *, model: str, second: str) -> dict:
    """Two judge runs collect the matches, and a second look decides which of them count."""
    runs = [match(questions, items, model=model, seed=seed) for seed in (1, 2)]
    by_id = {i["id"]: i for i in items}
    pairs = [
        (q, by_id[i])
        for q in questions
        for i in sorted({i for found, _ in runs for i in found[q["id"]]["items"]})
    ]
    verdicts, cost = hold(pairs, model=second) if pairs else ([], 0.0)
    order = [i["id"] for i in items]
    out = {"questions": len(questions), "items": len(items), "cost_usd": cost + sum(c for _, c in runs)}
    rows = [dict(q) for q in questions]
    for how in ("asks", "names"):
        matching = [
            [i["id"] for (p, i), v in zip(pairs, verdicts, strict=True) if p["id"] == q["id"] and v[how]]
            for q in questions
        ]
        places = reached(order, matching)
        out[how] = {
            "raised": sum(bool(m) for m in matching),
            "within": {
                k: {
                    "list": share_within(places, k),
                    "random": sum(expected_at_random(len(items), len(m), k) for m in matching)
                    / len(matching),
                }
                for k in (10, 20, 40)
                if k < len(items)
            },
        }
        for row, place in zip(rows, places, strict=True):
            row[how] = place
    return {**out, "rows": rows}


def show(result: dict, items: list[dict]) -> str:
    title = [i["title"] or i["question"] or i["detail"] for i in items]
    n = result["questions"]
    lines = [
        (
            f"{result['names']['raised']} of {n} questions are on the list of {result['items']} items "
            "with what is wrong in the documents."
        ),
        f"{result['asks']['raised']} of {n} when general questions count as well.",
        "",
        *(
            f"  first {k:>2} items  {v['list']:4.0%}   in random order {v['random']:4.0%}"
            for k, v in result["names"]["within"].items()
        ),
        "",
    ]
    for row in result["rows"]:
        place = row["names"] or row["asks"]
        mark = f"#{place}" if place else "missed"
        lines.append(f"{mark:>6}  {' '.join(row['question'].split())[:100]}")
        if place:
            lines.append(
                f"        {title[place - 1][:100]}{'' if row['names'] else '  (a general question)'}"
            )
    return "\n".join(lines)


def save(path: Path | None, value) -> None:
    words = json.dumps(value, indent=1, ensure_ascii=False) + "\n"
    if path:
        path.write_text(words)
        print(f"wrote {path}", file=sys.stderr)
    else:
        print(words)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="qp", description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--model", default=MODEL)
    todo = parser.add_subparsers(dest="todo", required=True)
    one = todo.add_parser("review", help="read a tender package and list what to ask")
    one.add_argument("folder", type=Path)
    one.add_argument("-o", "--out", type=Path)
    one = todo.add_parser("key", help="copy the bidders' questions out of the addenda and label them")
    one.add_argument("folder", type=Path)
    one.add_argument("--title", default="")
    one.add_argument("-o", "--out", type=Path)
    one = todo.add_parser("grade", help="see how many questions a list raised, and how far down")
    one.add_argument("key", type=Path)
    one.add_argument("list", type=Path)
    one.add_argument("-o", "--out", type=Path)
    args = parser.parse_args(argv)
    for path in (args.folder,) if hasattr(args, "folder") else (args.key, args.list):
        if not path.exists():
            raise SystemExit(f"there is no {path}")
        if path.is_dir() != hasattr(args, "folder"):
            raise SystemExit(f"{path} should be a {'folder' if hasattr(args, 'folder') else 'file'}")

    if args.todo == "review":
        package = read(args.folder)
        if not package.pages:
            raise SystemExit(f"no readable PDF below {args.folder}")
        print(
            f"{len(package.files)} files, {len(package.sheets)} sheets, {len(package.text_pages)} pages",
            file=sys.stderr,
        )
        items, turns = review(package, model=args.model, pictures=args.folder / ".pictures", effort="medium")
        print(f"{len(items)} points, ${sum(t.cost_usd for t in turns):.2f} at list price", file=sys.stderr)
        save(args.out, {"model": args.model, "files": package.files, "items": items})
    elif args.todo == "key":
        later = sources(args.folder)
        if not later:
            raise SystemExit(f"no questions found below {args.folder}")
        questions, _ = extract(later, model=args.model)
        labels, _ = label(args.title or args.folder.name, questions, model=args.model)
        for q, mark in zip(questions, labels, strict=True):
            q.update(about=mark["about"], kind=mark["kind"], gap=mark["gap"])
        gaps = sum(q["about"] == "gap" for q in questions)
        print(f"{len(questions)} questions, {gaps} about gaps in the documents", file=sys.stderr)
        save(args.out, questions)
    else:
        questions, items = read_key(args.key), read_list(args.list)
        result = grade(questions, items, model=args.model, second=SECOND)
        print(show(result, items))
        if args.out:
            save(args.out, result)


if __name__ == "__main__":
    main()
