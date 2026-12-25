import json
import sqlite3
import warnings
from pathlib import Path

import jsonschema
import numpy as np
import pandas as pd
import pytest

import plausibly
from plausibly.cli import main

COLUMNS = {"height": "human.height.adult@m", "rate": "economy.lending_rate", 'odd "name"': "human.blood.ph"}
PATIENTS = str(Path(__file__).parents[1] / "examples/patients.csv")


def good():
    return pd.DataFrame({"height": [1.72, np.nan], "rate": [4260.0, -1.0], 'odd "name"': [7.4, 7.0]})


def test_pandera_fails_the_impossible_and_warns_about_the_rare():
    pandera = pytest.importorskip("pandera")
    schema = plausibly.to_pandera(COLUMNS)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        schema.validate(good()[["height", 'odd "name"']].assign(rate=5.0))
    with pytest.warns(pandera.errors.SchemaWarning):
        schema.validate(good())
    with pytest.raises(pandera.errors.SchemaError, match="impossible human.height.adult"):
        schema.validate(good().assign(height=172.0))


def test_sql_runs_in_sqlite():
    db = sqlite3.connect(":memory:")
    db.execute(f'CREATE TABLE t (height REAL, rate REAL, "odd ""name""" REAL, {plausibly.to_sql(COLUMNS)})')
    db.execute("INSERT INTO t VALUES (1.72, 1, 7.4), (NULL, NULL, NULL)")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO t VALUES (172, 1, 7.4)")


def test_json_schema():
    schema = plausibly.to_json_schema(COLUMNS)
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.validate({"height": 1.72, "rate": None}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"height": 172}, schema)


def test_great_expectations():
    gx = pytest.importorskip("great_expectations")
    context = gx.get_context(mode="ephemeral")
    rules = plausibly.to_great_expectations(COLUMNS)
    suite = context.suites.add(gx.ExpectationSuite(name="limits", expectations=rules))
    batch = context.data_sources.add_pandas("p").add_dataframe_asset("a").add_batch_definition_whole_dataframe("b")
    run = lambda df: batch.get_batch({"dataframe": df}).validate(suite).success
    assert run(good())
    assert not run(good().assign(height=172.0))


def test_cli(capsys):
    assert main(["check", PATIENTS, "height=human.height.adult"]) == 1
    assert "lines 3, 5  1.72, 1.58 would be 172, 158 cm if written in m" in capsys.readouterr().out
    assert main(["check", PATIENTS, "--json", "glucose=human.blood.glucose.random"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert main(["suggest", PATIENTS]) == 0
    assert "height=human.height.adult" in capsys.readouterr().out
    assert main(["show", "human.height.adult"]) == 0
    assert "shortest-man-ever" in capsys.readouterr().out
    assert main(["list", "blood.gl"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 2
    assert main(["export", "sql", "h=human.height.adult"]) == 0
    assert capsys.readouterr().out.strip() == 'CHECK ("h" >= 50.0 AND "h" <= 290.0)'


@pytest.mark.parametrize(
    "args",
    [
        ["check", "nowhere.csv", "a=b"],
        ["check", PATIENTS, "height"],
        ["check", PATIENTS, "size=human.age"],
        ["show", "x"],
    ],
)
def test_cli_mistakes_exit_with_two(args, capsys):
    assert main(args) == 2
    assert capsys.readouterr().err.startswith("plausibly: ")
