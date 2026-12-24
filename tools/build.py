"""Validate registry/**/*.yaml and pack it into src/plausibly/registry.json.

python tools/build.py            write the file
python tools/build.py --check    fail when the file is out of date
"""

import json
import math
import re
import sys
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[1]
TARGET = ROOT / "src/plausibly/registry.json"
REQUIRED = {"id", "title", "unit", "impossible", "rare", "aliases", "sources", "reviewed"}
OPTIONAL = {"population", "also_seen_in", "note"}
BASES = {"definition", "physics", "record", "documented"}


def problems(entry, name):
    """Yield one sentence for every mistake in a registry file."""
    keys = set(entry)
    if keys - REQUIRED - OPTIONAL or REQUIRED - keys:
        yield f"missing {sorted(REQUIRED - keys)}, unknown {sorted(keys - REQUIRED - OPTIONAL)}"
        return
    if entry["id"] != name:
        yield f"the id should be {name} to match the file"
    sources = entry["sources"]
    limits = entry["impossible"]
    below, above, rare = limits["below"], limits["above"], entry["rare"]
    for side, limit in (("below", below), ("above", above)):
        if limit is None:
            continue
        if limit["basis"] not in BASES:
            yield f"{side} has basis {limit['basis']!r}, expected one of {sorted(BASES)}"
        if not limit.get("why"):
            yield f"{side} does not say why"
        if limit["basis"] in ("record", "documented"):
            if limit.get("source") not in sources:
                yield f"{side} needs a source that is listed under sources"
            x, v = limit["extreme"], limit["limit"]
            if (v >= x) if side == "below" else (v <= x):
                yield f"{side} is {v}, which would call the published {x} impossible"
            roomy = v <= x / 2 if side == "below" else v >= 2 * x
            if limit["basis"] == "documented" and not roomy and not limit.get("margin"):
                yield f"{side} rests on a single report, so leave a factor of two or explain the margin"
    if below and above and below["limit"] >= above["limit"]:
        yield "the lower limit is not below the upper limit"
    if rare:
        low, high = rare["below"], rare["above"]
        if not low < high:
            yield "the rare band is empty"
        if (below and low < below["limit"]) or (above and high > above["limit"]):
            yield "the rare band reaches past an impossible limit"
        if rare.get("source") not in sources:
            yield "the rare band needs a source that is listed under sources"
        if not entry.get("population"):
            yield "a rare band only means something for a stated population"
    for unit in entry.get("also_seen_in", []):
        if not (math.isfinite(unit["factor"]) and unit["factor"] > 0) or unit["unit"] == entry["unit"]:
            yield f"unit {unit['unit']} needs a positive factor and a name of its own"
    for key, source in sources.items():
        if not re.match(r"https?://", source.get("url", "")) or not source.get("title"):
            yield f"source {key} needs a title and a url"
        try:
            date.fromisoformat(source["read"])
        except (KeyError, TypeError, ValueError):
            yield f"source {key} needs the date on which you read it"


def load(root=ROOT / "registry"):
    entries, errors = {}, []
    for path in sorted(root.rglob("*.yaml")):
        name = path.relative_to(root).with_suffix("").as_posix().replace("/", ".")
        entry = yaml.safe_load(path.read_text(encoding="utf8"))
        errors += [f"{path.relative_to(root)}: {p}" for p in problems(entry, name)]
        entries[name] = entry
    return entries, errors


if __name__ == "__main__":
    entries, errors = load()
    if errors:
        sys.exit("\n".join(errors))
    text = json.dumps(entries, ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        if TARGET.read_text(encoding="utf8") != text:
            sys.exit("registry.json is out of date, run python tools/build.py")
    else:
        TARGET.write_text(text, encoding="utf8", newline="\n")
    print(f"{len(entries)} quantities are valid")
