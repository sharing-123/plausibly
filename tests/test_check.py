import json

import numpy as np
import pandas as pd
import pytest

from plausibly import check, quantities, suggest

H = {"height": "human.height.adult"}


def frame(*values, name="height", **kw):
    return pd.DataFrame({name: pd.Series(values, **kw)})


def only(report):
    return report.columns[0]


def test_metres_among_centimetres():
    c = only(check(frame(172, 1.72, 165, 1.58), H))
    assert c.impossible == [1, 3]
    assert [(g.unit, g.rows, g.readings) for g in c.guesses] == [("m", [1, 3], [172.0, 158.0])]


def test_fahrenheit_among_celsius():
    c = only(check(frame(36.8, 98.6, 103.5, name="t"), {"t": "human.temperature.body"}))
    assert {r: g.unit for g in c.guesses for r in g.rows} == {1: "[degF]", 2: "[degF]"}


def test_decimal_slip():
    assert only(check(frame(17.8, 170), H)).guesses[0].unit is None


def test_rare_is_never_an_error():
    report = check(frame(172, 205, 140), H)
    assert report.ok and only(report).rare == [1, 2]
    assert "Rare but possible" in str(report) and "impossible, meaning" not in str(report)


@pytest.mark.parametrize("q", quantities().values(), ids=lambda q: q.id)
def test_limits_themselves_are_allowed_and_a_step_beyond_is_not(q):
    inside = [x for x in (q.low, q.high, q.rare_low, q.rare_high) if x is not None]
    extremes = [b["extreme"] for b in q.raw["impossible"].values() if b and "extreme" in b]
    if inside:
        assert check(frame(*inside, *extremes, name="x", dtype=float), {"x": q.id}).ok
    for x, step in ((q.low, -1e-6), (q.high, 1e-3)):
        if x is not None:
            assert not check(frame(x + step, name="x"), {"x": q.id}).ok


def test_possible_value_in_another_unit_is_questioned_but_passes():
    report = check(frame(92, 5.4, 88, 101, name="g"), {"g": "human.blood.glucose.random"})
    assert report.ok
    assert [(g.unit, g.rows) for g in only(report).questioned] == [("mmol/L", [1])]


def test_true_hypoglycaemia_is_not_questioned():
    assert not only(check(frame(92, 40, 88, name="g"), {"g": "human.blood.glucose.random"})).questioned


def test_whole_column_in_another_unit():
    kilograms = np.linspace(55, 110, 40)
    creatinine = frame(*np.linspace(60, 110, 40), name="c")
    assert only(check(creatinine, {"c": "human.blood.creatinine"})).whole_column == "umol/L"
    assert only(check(frame(*kilograms, name="w"), {"w": "human.weight.adult"})).whole_column is None


def test_declared_unit_is_used():
    assert check(frame(1.72, 1.58), {"height": "human.height.adult@m"}).ok
    c = only(check(frame(1.72, 172.0), {"height": "human.height.adult@m"}))
    assert c.impossible == [1] and c.guesses[0].unit == "cm"


@pytest.mark.parametrize(
    "series",
    [
        pd.Series([], dtype=float),
        pd.Series([170.0]),
        pd.Series([None, None], dtype=object),
        pd.Series([np.nan, 170]),
        pd.Series([170, None], dtype="Int64"),
        pd.Series(["170", " 171 "]),
        pd.Series(["170", "171"], dtype="category"),
        pd.Series([170, 180], dtype="int16"),
    ],
)
def test_awkward_columns_pass(series):
    before = series.copy()
    assert check(series.to_frame("height"), H).ok
    pd.testing.assert_series_equal(series, before)


def test_text_is_reported_as_unreadable():
    c = only(check(frame(170, "tall", None, "１７０cm"), H))
    assert c.unreadable == [1, 3] and c.count == 1


def test_infinity_is_impossible_even_without_a_limit():
    report = check(frame(1.0, np.inf, name="r"), {"r": "economy.lending_rate"})
    assert not report.ok
    json.loads(report.to_json())


@pytest.mark.parametrize("values", [[True, False], pd.to_datetime(["2020-01-01"]), pd.to_timedelta([1])])
def test_columns_that_are_not_numbers(values):
    with pytest.raises(TypeError, match="not numbers"):
        check(pd.DataFrame({"height": values}), H)


def test_missing_and_duplicate_names():
    with pytest.raises(KeyError, match="no column 'size'"):
        check(frame(1), {"size": "human.height.adult"})
    with pytest.raises(ValueError, match="2 columns called"):
        check(pd.DataFrame([[1, 2]], columns=["height", "height"]), H)


def test_multiindex_and_repeated_labels():
    df = pd.DataFrame({("body", "tinggi 身長"): [170, 1.7]}, index=["a", "a"])
    report = check(df, {("body", "tinggi 身長"): "human.height.adult"})
    assert report.to_frame().row.tolist() == ["a"]
    assert "身長" in str(report) and json.loads(report.to_json())["ok"] is False


def test_frame_and_json_agree():
    report = check(frame(172, 1.72, 205), H)
    table = report.to_frame()
    assert table.kind.tolist() == ["impossible", "rare"]
    assert table.likely_value[0] == 172
    data = json.loads(report.to_json())["columns"][0]
    assert data["impossible"] == [{"row": 1, "value": 1.72}] and data["rare"] == [{"row": 2, "value": 205.0}]


def test_a_million_rows_stay_readable():
    values = np.random.default_rng(0).normal(170, 9, 1_000_000)
    values[::1000] /= 100
    report = check(pd.DataFrame({"height": values}), H)
    assert len(only(report).impossible) == 1000
    assert len(str(report)) < 900


def test_suggestions_depend_on_name_and_values():
    df = pd.DataFrame(
        {
            "Body Height (cm)": [170, 165, 181],
            "tempF": [98.1, 99.0, 98.6],
            "glucose_mmol_l": [5.1, 6.0, 5.5],
            "latitude": [51.5, -6.2, 40.7],
            "favourite colour": ["red", "blue", "red"],
            "when": pd.to_datetime(["2020-01-01"] * 3),
        }
    )
    found = {s.column: s.quantity for s in suggest(df)}
    assert found["Body Height (cm)"] == "human.height.adult"
    assert found["glucose_mmol_l"] == "human.blood.glucose.random@mmol/L"
    assert found["latitude"] == "geography.latitude"
    assert not {"favourite colour", "when"} & set(found)
    assert suggest(df.head(0)) is not None


def test_a_crowd_of_inches_is_questioned_but_one_short_adult_is_not():
    centimetres = np.linspace(150, 190, 95).tolist()
    c = only(check(frame(*centimetres, 60, 64, 68, 70, 72), H))
    assert [(g.unit, len(g.rows)) for g in c.questioned] == [("[in_i]", 5)]
    assert not only(check(frame(*centimetres, 68), H)).questioned


def test_an_anaemic_ward_is_not_mistaken_for_another_unit():
    haemoglobin = np.linspace(6, 15, 60)
    assert not only(check(frame(*haemoglobin, name="h"), {"h": "human.blood.hemoglobin"})).questioned


def test_ifcc_units_among_ngsp_percent():
    c = only(check(frame(5.4, 6.1, 53, 48, name="a"), {"a": "human.blood.hba1c"}))
    assert [g.unit for g in c.questioned] == ["mmol/mol"]


def test_fractions_in_a_percent_column():
    assert only(check(frame(0.98, 0.97, 0.99, 0.95, 0.96, name="s"), {"s": "human.spo2"})).whole_column == "1"
    assert only(check(frame(98, 97, 99, 1, 96, name="s"), {"s": "human.spo2"})).whole_column is None


@pytest.mark.parametrize("quantity, centre", [("human.temperature.body", 103), ("human.height.adult", 1.7)])
def test_a_large_column_that_is_wrong_throughout_is_still_quick(quantity, centre):
    import time

    df = frame(*np.random.default_rng(1).normal(centre, centre / 40, 200_000), name="x")
    start = time.perf_counter()
    assert len(str(check(df, {"x": quantity}))) < 1200
    assert time.perf_counter() - start < 10
