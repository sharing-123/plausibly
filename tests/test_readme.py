"""The README may only quote numbers that the evidence script measured."""

import json
import re
from pathlib import Path

import pytest

from plausibly.cli import main

ROOT = Path(__file__).parents[1]
README = (ROOT / "README.md").read_text("utf8")
E = json.loads((ROOT / "docs/evidence.json").read_text("utf8"))
PLANTED, KINDS = E["planted"], [s["named"] / s["planted"] for s in E["planted"]["each"]]
BASIS = E["registry"]["limits_by_basis"]


@pytest.mark.parametrize(
    "sentence",
    [
        f"checked {E['people']['total']['values']:,} adult and child values",
        f"{E['people']['total']['questioned']} had their unit questioned and {E['people']['total']['rare']:,} were noted as rare",
        f"Another {E['weather']['total']['values']:,} weather readings",
        f"and {E['weather']['total']['questioned']} questions",
        f"Out of {PLANTED['planted']:,} planted errors, {PLANTED['named']:,} came back",
        f"repeated that for {PLANTED['kinds']} pairs",
        f"{sum(k >= 0.95 for k in KINDS)} of {len(KINDS)} kinds of unit error are named at least 95 percent",
        f"The {sum(k < 0.1 for k in KINDS)} kinds on the right",
        f"Of the {E['registry']['limits']} impossible limits on file, {BASIS['definition'] + BASIS['physics']} follow",
        f"A record fixes another {BASIS['record']}. The remaining {BASIS['documented']} rest",
        f"On {E['registry']['open_ends']} sides",
        f"There are {E['registry']['quantities']} so far, {E['registry']['domains']['human']} of them about people",
        f"takes {E['seconds_per_million']:.1f} seconds",
        f"clinops {E['clinops']['version']}",
        f"clips 1.72 to {E['clinops']['height_after'][1]:g} cm",
    ],
)
def test_numbers(sentence):
    assert sentence in README


def test_no_impossible_value_among_the_genuine():
    assert E["people"]["total"]["impossible"] == E["weather"]["total"]["impossible"] == 0


def test_the_printed_report_is_real(capsys):
    main(
        [
            "check",
            str(ROOT / "examples/patients.csv"),
            "height=human.height.adult",
            "temperature=human.temperature.body",
        ]
    )
    assert capsys.readouterr().out.strip() == re.search(r"```text\n(.*?)\n```", README, re.DOTALL)[1]


def test_links_and_pictures_exist():
    links = re.findall(r'(?:src|srcset|href)="([^"]+)"|\]\(([^)]+)\)', README)
    for link in (a or b for a, b in links):
        if not link.startswith(("http", "#")):
            assert (ROOT / link).exists(), link
