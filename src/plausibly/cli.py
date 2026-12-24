"""plausibly check data.csv height=human.height.adult"""

import argparse
import json
import sys

import pandas as pd

from . import __version__, export
from .core import check
from .match import suggest
from .registry import plain, quantities, resolve


def _pairs(items):
    out = {}
    for item in items:
        name, sep, quantity = item.rpartition("=")
        if not sep:
            raise ValueError(f"{item!r} should look like column=quantity, for example height=human.height.adult")
        out[name] = quantity
    return out


def _show(name):
    q, _ = resolve(name)
    lines = [f"{q.id}\n{q.title}, in {plain(q.unit)}"]
    for word, b in (("below", q.raw["impossible"]["below"]), ("above", q.raw["impossible"]["above"])):
        if b:
            url = q.raw["sources"][b["source"]]["url"] if "source" in b else b["basis"]
            lines.append(f"impossible {word} {b['limit']:g}\n  {b['why']}\n  {url}")
        else:
            lines.append(f"no limit {word}")
    if rare := q.raw["rare"]:
        source = q.raw["sources"][rare["source"]]
        lines.append(f"rare outside {rare['below']:g} to {rare['above']:g}, the central {rare['central']} percent")
        lines.append(f"  {q.raw['population']}\n  {source['title']}\n  {source['url']}")
    if q.raw.get("note"):
        lines.append(q.raw["note"])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="plausibly", description="Published limits for the numbers in your data.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check", help="find impossible values in a CSV file")
    p.add_argument("file")
    p.add_argument("columns", nargs="+", metavar="column=quantity[@unit]")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("suggest", help="propose a quantity for each column")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("list", help="list the quantities")
    p.add_argument("text", nargs="?", default="")
    p = sub.add_parser("show", help="show one quantity and its sources")
    p.add_argument("quantity")
    p = sub.add_parser("export", help="write the limits for another tool")
    p.add_argument("format", choices=["sql", "json-schema", "great-expectations"])
    p.add_argument("columns", nargs="+", metavar="column=quantity[@unit]")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        return _run(args)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(f"plausibly: {error.args[0] if isinstance(error, KeyError) else error}", file=sys.stderr)
        return 2


def _run(args):
    if args.command == "check":
        report = check(pd.read_csv(args.file, skip_blank_lines=False), _pairs(args.columns))
        report.first_line = 2
        print(report.to_json() if args.json else report)
        return 0 if report.ok else 1
    if args.command == "suggest":
        found = suggest(pd.read_csv(args.file))
        if args.json:
            print(json.dumps([vars(s) for s in found], ensure_ascii=False, indent=2))
        elif found:
            print(*found, sep="\n")
            print(
                f"\nIf these are right, run\nplausibly check {args.file} "
                + " ".join(f"{s.column}={s.quantity}" for s in found)
            )
        else:
            print("No column looks familiar. See plausibly list for the quantities.")
        return 0
    if args.command == "list":
        for q in quantities().values():
            if args.text.lower() in f"{q.id} {q.title}".lower():
                print(f"{q.id:34} {q.title}, {plain(q.unit)}")
        return 0
    if args.command == "show":
        print(_show(args.quantity))
        return 0
    columns = _pairs(args.columns)
    if args.format == "sql":
        print(export.to_sql(columns))
    else:
        make = export.to_json_schema if args.format == "json-schema" else export.to_great_expectations
        print(json.dumps(make(columns), indent=2, ensure_ascii=False))
    return 0
