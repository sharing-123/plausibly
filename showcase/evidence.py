"""Measure every number the README quotes and write docs/evidence.json.

python showcase/evidence.py        needs uv on the path for the clinops comparison
"""

import json
import statistics
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
from publicdata import INDICATORS, SURVEY, city_elevation, nhanes, weather, worldbank

import plausibly

SEED, PLANTED = 20261224, 200
PATIENTS = ROOT / "examples/patients.csv"
DEMO = {
    "height": "human.height.adult",
    "temperature": "human.temperature.body",
    "ph": "human.blood.ph",
    "glucose": "human.blood.glucose.random",
}
CLINOPS = """
import json, logging, sys
import pandas as pd
from importlib.metadata import version
from clinops.preprocess import ClinicalOutlierClipper
logging.disable(50)
before = pd.read_csv(sys.argv[1])
after = ClinicalOutlierClipper().fit_transform(before.copy())
print(json.dumps({"version": version("clinops"), "height_before": before.height.tolist(), "height_after": after.height.tolist(),
                  "glucose_changed": int((before.glucose != after.glucose).sum())}))
"""


def judge(q, values):
    c = plausibly.check(pd.DataFrame({"x": values}), {"x": q}).columns[0]
    return {
        "quantity": q,
        "values": c.count,
        "impossible": len(c.impossible),
        "impossible_values": [c.values[r] for r in c.impossible][:20],
        "questioned": sum(len(g.rows) for g in c.questioned),
        "rare": len(c.rare),
    }


def total(rows):
    out = {k: sum(r[k] for r in rows) for k in ("values", "impossible", "questioned", "rare")}
    return out | {"quantities": len(rows)}


def planted(q, values, rng):
    """Rewrite some genuine values in each other unit and count how many are noticed and named correctly."""
    quantity = plausibly.quantities()[q]
    for unit in quantity.units:
        if unit == quantity.unit or len(values) < 2 * PLANTED:
            continue
        data = values.copy()
        rows = rng.choice(len(data), PLANTED, replace=False)
        data[rows] = [quantity.express(v, unit) for v in data[rows]]
        c = plausibly.check(pd.DataFrame({"x": data}), {"x": q}).columns[0]
        named = {r: g.unit for g in c.guesses + c.questioned for r in g.rows}
        seen = set(c.impossible) | {r for g in c.questioned for r in g.rows}
        yield {
            "quantity": q,
            "unit": unit,
            "planted": PLANTED,
            "noticed": len(seen & set(rows.tolist())),
            "named": sum(named.get(r) == unit for r in rows.tolist()),
        }


def main():
    rng = np.random.default_rng(SEED)
    survey = {q: nhanes(q, "2021")[0] for q in SURVEY}
    station = {q: v.dropna().to_numpy() for q, v in weather(5).items()}
    people = [judge(q, v) for q, v in survey.items()]
    sky = [judge(q, v) for q, v in station.items()]
    countries = [judge(q, worldbank(q)) for q in INDICATORS] + [judge("geography.elevation.city", city_elevation())]
    adult = [q for q in SURVEY if not q.endswith(".child")]
    shifted = {
        "children aged 2 to 19 held against the adult bands": (2, 19),
        "people aged 75 and over": (75, 200),
    }
    shifted = {name: [judge(q, nhanes(q, "2021", ages)[0]) for q in adult] for name, ages in shifted.items()}
    slips = [row for q, v in (survey | station).items() for row in planted(q, v, rng)]

    known = plausibly.quantities().values()
    limits = [b for q in known for b in q.raw["impossible"].values() if b]
    report = plausibly.check(pd.read_csv(PATIENTS), DEMO)

    big = pd.DataFrame({"x": rng.normal(170, 9, 1_000_000)})
    times = []
    for _ in range(7):
        start = time.perf_counter()
        plausibly.check(big, {"x": "human.height.adult"})
        times.append(time.perf_counter() - start)

    run = [
        "uv",
        "run",
        "--no-project",
        "--python",
        "3.12",
        "--with",
        "clinops==0.7.1",
        "python",
        "-c",
        CLINOPS,
        str(PATIENTS),
    ]
    clinops = json.loads(subprocess.run(run, capture_output=True, text=True, check=True).stdout.splitlines()[-1])

    evidence = {
        "seed": SEED,
        "registry": {
            "quantities": len(known),
            "domains": Counter(q.id.split(".")[0] for q in known),
            "limits": len(limits),
            "limits_by_basis": Counter(b["basis"] for b in limits),
            "limits_with_a_publication": sum("source" in b for b in limits),
            "rare_bands": sum(q.raw["rare"] is not None for q in known),
            "open_ends": sum(b is None for q in known for b in q.raw["impossible"].values()),
            "sources": len({s["url"] for q in known for s in q.raw["sources"].values()}),
        },
        "people": {"data": "NHANES August 2021 to August 2023", "total": total(people), "each": people},
        "shifted": {name: {"total": total(rows), "each": rows} for name, rows in shifted.items()},
        "weather": {"data": "NOAA GSOD 2023, stations not used for the bands", "total": total(sky), "each": sky},
        "countries": {
            "data": "World Bank and GeoNames, also used for the bands",
            "total": total(countries),
            "each": countries,
        },
        "planted": {
            "each_kind": PLANTED,
            "kinds": len(slips),
            "planted": sum(s["planted"] for s in slips),
            "noticed": sum(s["noticed"] for s in slips),
            "named": sum(s["named"] for s in slips),
            "each": slips,
        },
        "demo": report.to_dict() | {"text": str(report)},
        "clinops": clinops,
        "seconds_per_million": round(statistics.median(times), 3),
        "bands": {
            q.id: {
                "title": q.title,
                "unit": plausibly.registry.plain(q.unit),
                "low": q.low,
                "rare_low": q.rare_low,
                "rare_high": q.rare_high,
                "high": q.high,
            }
            for q in known
        },
    }
    rng = np.random.default_rng(SEED)
    evidence["beads"] = {
        q: [round(float(x), 2) for x in rng.choice(survey[q], 160, replace=False)]
        for q in (
            "human.height.adult",
            "human.blood.sodium",
            "human.blood.glucose.random",
            "human.blood_pressure.systolic",
        )
    }
    evidence["beads"]["weather.pressure.sea_level"] = [
        round(float(x), 1) for x in rng.choice(station["weather.pressure.sea_level"], 160, replace=False)
    ]
    (ROOT / "docs/evidence.json").write_text(
        json.dumps(evidence, indent=1, ensure_ascii=False) + "\n", "utf8", newline="\n"
    )
    for name in ("people", "weather", "countries"):
        print(name, evidence[name]["total"])
        print(
            "  flagged",
            [
                (r["quantity"], r["impossible_values"], r["questioned"])
                for r in evidence[name]["each"]
                if r["impossible"] or r["questioned"]
            ],
        )
    for name, rows in shifted.items():
        print(
            name,
            total(rows),
            [(r["quantity"], r["impossible"], r["questioned"]) for r in rows if r["impossible"] or r["questioned"]],
        )
    print("planted", {k: v for k, v in evidence["planted"].items() if k != "each"})
    print(
        "  weakest",
        sorted((round(s["named"] / s["planted"], 2), s["quantity"], s["unit"], s["noticed"]) for s in slips)[:28],
    )
    print(evidence["registry"], clinops, evidence["seconds_per_million"])


if __name__ == "__main__":
    main()
