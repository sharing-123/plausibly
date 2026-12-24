import copy
import math

import pytest
from build import TARGET, load, problems

from plausibly import quantities
from plausibly.registry import resolve

ENTRIES, ERRORS = load()


def test_every_file_is_valid_and_packed():
    import json

    assert ERRORS == []
    assert json.loads(TARGET.read_text("utf8")) == ENTRIES
    assert len(ENTRIES) >= 60


def broken(change):
    entry = copy.deepcopy(ENTRIES["human.height.adult"])
    change(entry)
    return " ".join(problems(entry, "human.height.adult"))


@pytest.mark.parametrize(
    "change, complaint",
    [
        (lambda e: e["impossible"]["above"].update(limit=270), "would call the published 272 impossible"),
        (lambda e: e["impossible"]["above"].update(source="nobody"), "needs a source"),
        (lambda e: e["impossible"]["above"].update(basis="documented"), "factor of two"),
        (lambda e: e["impossible"]["above"].update(basis="hunch"), "expected one of"),
        (lambda e: e["rare"].update(above=400), "reaches past"),
        (lambda e: e.pop("sources"), "missing"),
        (lambda e: e["sources"]["tall"].update(read="yesterday"), "date"),
        (lambda e: e["also_seen_in"][0].update(factor=0), "positive factor"),
    ],
)
def test_validator_catches(change, complaint):
    assert complaint in broken(change)


@pytest.mark.parametrize("q", quantities().values(), ids=lambda q: q.id)
def test_units_survive_a_round_trip(q):
    for unit in q.units:
        for x in (q.low, q.high, q.rare_low, q.rare_high):
            if x is not None:
                assert math.isclose(q.convert(q.express(x, unit), unit), x, rel_tol=1e-8, abs_tol=1e-6)


# Pairs worked out by hand or taken from the definition of the unit, not from the registry.
@pytest.mark.parametrize(
    "spec, written, canonical",
    [
        ("human.temperature.body@F", 98.6, 37.0),
        ("weather.air_temperature@K", 273.15, 0.0),
        ("human.height.adult@in", 72, 182.88),
        ("human.weight.adult@lb", 220.462, 100.0),
        ("human.blood.glucose.random@mmol/L", 5.551, 100.0),
        ("human.blood.creatinine@umol/L", 88.42, 1.0),
        ("human.blood.cholesterol.total@mmol/L", 5.172, 200.0),
        ("human.blood.triglycerides@mmol/L", 1.129, 100.0),
        ("human.blood.bilirubin.total@umol/L", 17.1, 1.0),
        ("human.blood.uric_acid@umol/L", 356.9, 6.0),
        ("human.blood.calcium@mmol/L", 2.495, 10.0),
        ("human.blood.urea_nitrogen@mmol/L", 7.14, 20.0),
        ("human.blood.hba1c@mmol/mol", 53, 7.0),
        ("human.blood.hemoglobin@mmol/L", 9.31, 15.0),
        ("human.blood_pressure.systolic@kPa", 16.0, 120.0),
        ("weather.pressure.sea_level@inHg", 29.92, 1013.2),
        ("weather.wind_speed@knots", 1.94384, 1.0),
        ("weather.wind_speed@mph", 2.23694, 1.0),
        ("geography.elevation.land@ft", 29031.7, 8848.86),
    ],
)
def test_conversions(spec, written, canonical):
    q, unit = resolve(spec)
    assert q.convert(written, unit) == pytest.approx(canonical, rel=2e-3, abs=1e-9)


def test_unknown_names_are_answered_with_help():
    with pytest.raises(ValueError, match="Did you mean human.height.adult"):
        resolve("human.hieght.adult")
    with pytest.raises(ValueError, match=r"Known units are cm, m"):
        resolve("human.height.adult@parsec")
