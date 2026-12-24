"""Recompute every rare band that comes from public data and write it back to the registry.

python tools/derive.py            rewrite the bands
python tools/derive.py --check    fail when a stored band differs from the data
"""

import sys
from datetime import date
from pathlib import Path

import numpy as np
import yaml
from publicdata import GEONAMES, GSOD, INDICATORS, NHANES, SURVEY, city_elevation, nhanes, weather, worldbank

REGISTRY = Path(__file__).parents[1] / "registry"
TAILS = np.array([0.005, 0.995])


def quantiles(values, weights=None):
    order = np.argsort(values)
    weights = np.ones(len(values)) if weights is None else weights
    share = (np.cumsum(weights[order]) - weights[order] / 2) / weights.sum()
    return np.interp(TAILS, share, values[order])


def bands():
    for q, (file, *_) in SURVEY.items():
        values, weights = nhanes(q, "2017")
        yield (
            q,
            values,
            weights,
            "nhanes",
            "NHANES 2017 to March 2020, " + file,
            f"{NHANES}/2017/DataFiles/P_{file}.htm",
        )
    for q, code in INDICATORS.items():
        yield (
            q,
            worldbank(q),
            None,
            "worldbank",
            "World Bank indicator " + code,
            "https://data.worldbank.org/indicator/" + code,
        )
    yield "geography.elevation.city", city_elevation(), None, "geonames", "GeoNames cities15000", GEONAMES
    for q, values in weather(0).items():
        yield (
            q,
            values.dropna().to_numpy(),
            None,
            "gsod",
            "NOAA Global Summary of the Day 2023, one station in ten",
            GSOD,
        )


def main():
    wrong = 0
    for q, values, weights, key, title, url in bands():
        path = REGISTRY / q.split(".")[0] / (q.split(".", 1)[1] + ".yaml")
        entry = yaml.safe_load(path.read_text(encoding="utf8"))
        low, high = (float(f"{x:.4g}") for x in quantiles(values, weights))
        band = {"below": low, "above": high, "central": 99, "n": len(values), "source": key}
        if "--check" in sys.argv:
            if entry["rare"] != band:
                wrong += 1
                print(q, "stored", entry["rare"], "computed", band)
            continue
        entry["rare"] = band
        entry["sources"][key] = {"title": title, "url": url, "read": date.today().isoformat()}
        path.write_text(yaml.safe_dump(entry, sort_keys=False, allow_unicode=True, width=100), encoding="utf8")
        print(f"{q:42} {low:>10g} {high:>10g} {len(values):>8,}  observed {values.min():g} to {values.max():g}")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
