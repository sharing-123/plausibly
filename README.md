<p align="center"><img src="assets/banner.webp" width="100%" alt="plausibly, published limits for the numbers in your data"></p>

<h1 align="center">plausibly</h1>

<p align="center"><em>It knows that nobody is 1.72 centimetres tall, and that 98.6 is a fine temperature in the wrong column.</em></p>

<p align="center">
  <a href="https://pypi.org/project/plausibly/"><img src="https://img.shields.io/pypi/v/plausibly?style=for-the-badge&label=PyPI&color=dcb06a&labelColor=1a1222" alt="Version on PyPI"></a>
  <a href="https://colab.research.google.com/github/sharing-123/plausibly/blob/main/plausibly.ipynb"><img src="https://img.shields.io/badge/Open_in-Colab-dcb06a?style=for-the-badge&labelColor=1a1222&logo=googlecolab&logoColor=dcb06a" alt="Open the notebook in Colab"></a>
  <a href="registry"><img src="https://img.shields.io/badge/Quantities-80-dcb06a?style=for-the-badge&labelColor=1a1222" alt="80 quantities"></a>
  <a href="#does-it-cry-wolf"><img src="https://img.shields.io/badge/Called_impossible-0_of_220%2C814-b3123a?style=for-the-badge&labelColor=1a1222" alt="0 of 220,814 genuine values called impossible"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11_to_3.14-6b4a7a?style=for-the-badge&labelColor=1a1222&logo=python&logoColor=dcb06a" alt="Python 3.11 to 3.14"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6b4a7a?style=for-the-badge&labelColor=1a1222" alt="MIT licence"></a>
</p>

<p align="center"><a href="#try-it">How to use it</a> &nbsp;·&nbsp; <a href="https://colab.research.google.com/github/sharing-123/plausibly/blob/main/plausibly.ipynb">Notebook</a> &nbsp;·&nbsp; <a href="#impossible-is-not-the-same-as-rare">Impossible and rare</a> &nbsp;·&nbsp; <a href="#does-it-cry-wolf">Evidence</a> &nbsp;·&nbsp; <a href="#where-it-falls-short">Limits</a> &nbsp;·&nbsp; <a href="CONTRIBUTING.md">Add a quantity</a></p>

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-light.svg">
  <img src="assets/stats-dark.svg" width="100%" alt="80 quantities on file, 0 of 220,814 genuine values called impossible, 73% of planted unit errors named, a million values checked in 0.1 seconds">
</picture>

<p align="center"><img src="assets/journey.webp" width="100%" alt="A walk through a dark hall of brass and glass instruments, each showing one measurement of this project"></p>
<p align="center"><sub>One walk past all seven instruments. The beads and rods are drawn from the measurements in <a href="docs/evidence.json">evidence.json</a>. <a href="https://sharing-123.github.io/plausibly/">Walk it yourself</a>.</sub></p>

## Try it

The [notebook](https://colab.research.google.com/github/sharing-123/plausibly/blob/main/plausibly.ipynb) runs in your browser and shows every step below with its output.

### 1. Install

```bash
pip install plausibly
```

### 2. Find the names

Every quantity has a name such as `human.height.adult`. Ask for the ones that fit your columns.

```bash
plausibly suggest patients.csv
```

It says how sure it is about each one, and you decide which to use.

### 3. Check the file

```bash
plausibly check patients.csv height=human.height.adult temperature=human.temperature.body
```

The file in [examples](examples/patients.csv) mixes metres with centimetres and has two Fahrenheit readings in a Celsius column. This is what comes back.

```text
height  (Standing height, adult, cm)
  3 of 7 values are impossible, meaning below 50 or above 290 cm
    lines 3, 5  1.72, 1.58 would be 172, 158 cm if written in m
    line 8  17.8 would be 178 cm if the decimal point slipped
    limit from https://www.guinnessworldrecords.com/world-records/67521-shortest-man-ever
    limit from https://www.guinnessworldrecords.com/world-records/tallest-man-ever

temperature  (Core body temperature, °C)
  2 of 7 values are impossible, meaning below 0 or above 50 °C
    lines 4, 6  98.6, 99.1 would be 37, 37.28 °C if written in °F
    limit from https://doi.org/10.1016/j.wem.2020.02.003
    limit from https://doi.org/10.1016/S0196-0644(82)80099-1

Rare but possible, so not counted as errors: 1 in height, 1 in temperature.
```

The exit code is 1 when something is impossible, 0 when nothing is and 2 when the command itself is wrong. Add `--json` for a machine.

### 4. Or do it in Python

The same check takes a mapping from column to quantity and never touches your data.

```python
import pandas as pd
import plausibly

df = pd.read_csv("patients.csv")
report = plausibly.check(df, {"height": "human.height.adult", "glucose": "human.blood.glucose.random"})

print(report)  # the text above
report.ok  # False when anything is impossible
report.to_frame()  # one line per finding, with the likely unit and what it would read
```

If a whole column is written in another unit, add it after an `@`, as in `human.height.adult@m`.

| Finding | What it means | What to do |
|---|---|---|
| impossible | It breaks a definition, a law of physics or a published record. | Treat it as an error. |
| the unit looks wrong | It could exist, but it fits another unit much better. | Look at the source. |
| rare | It lies outside the central 99 percent of a named population. | Leave it in. |

<table>
<tr>
<td width="50%"><img src="assets/heights.webp" width="100%" alt="An astrolabe holding 160 heights, with two red beads at the bottom of the scale"><br><sub>160 real adults hang under the porcelain arc. Two patients start at the foot of the scale until metres are read as metres.</sub></td>
<td width="50%"><img src="assets/thermometer.webp" width="100%" alt="A glass thermometer falling from 98.6 to 37 degrees"><br><sub>The red ring marks 50 °C, a little above the hottest patient known to have lived.</sub></td>
</tr>
</table>

## Impossible is not the same as rare

Every quantity is a short YAML file with two separate ideas in it. A value is impossible when it breaks a definition, a law of physics or the most extreme case we could find in print. It is rare when it falls outside the central 99 percent of a named population. Only the first is reported as an error. A woman of 140 cm is short, and your pipeline should leave her in.

```yaml
id: human.height.adult
unit: cm
impossible:
  above:
    limit: 290
    basis: record
    extreme: 272
    why: Above the tallest person ever verified.
rare:
  below: 144.8
  above: 193.0
  central: 99
  n: 8395
  source: nhanes
```

Of the 131 impossible limits on file, 81 follow from a definition or from physics and need no citation. A record fixes another 23. The remaining 27 rest on an extreme case report that nobody calls the maximum, so they leave a factor of two beyond it or explain a smaller margin. On 29 sides we found nothing we could defend and left the limit open.

The rare bands for the body and the laboratory come from the American NHANES survey, with its sampling weights. Those for weather come from NOAA station days, and those for countries from the World Bank. `python tools/derive.py --check` recomputes them from the raw files. `plausibly show human.blood.sodium` prints the reasoning behind any entry.

<p align="center"><img src="assets/balance.webp" width="100%" alt="A balance with a 30 cm block on one pan and a 172 cm column on the other"></p>
<p align="center"><sub>We gave the same file to clinops 0.7.1, the closest tool we found. Its default clips 1.72 to 30 cm. The <a href="design/novelty.md">comparison</a> covers five others.</sub></p>

## Use the limits elsewhere

The checks you already run can take over from here.

```python
columns = {"height": "human.height.adult", "wind": "weather.wind_speed@km/h"}

plausibly.to_pandera(columns)  # impossible fails, rare raises a SchemaWarning
plausibly.to_great_expectations(columns)  # expectations for a suite
plausibly.to_sql(columns)  # CHECK ("height" >= 50.0 AND "height" <= 290.0), ...
plausibly.to_json_schema(columns)  # minimum and maximum for one record
```

Each of these runs against the real library in the test suite, and the SQL runs in SQLite.

## Does it cry wolf

The bands were computed from the survey of 2017 to March 2020. We then checked 220,814 adult and child values from the survey of 2021 to 2023, which had no part in them. None was called impossible, 4 had their unit questioned and 2,297 were noted as rare, close to the one in a hundred you would expect. Another 2,625,801 weather readings from stations that were left out gave no impossible value either, and 19 questions.

<p align="center"><img src="assets/genuine.webp" width="100%" alt="A sphere of 2,208 beads around a glass globe, 23 of them brass"></p>
<p align="center"><sub>One bead for every hundred genuine measurements. The 23 brass ones are the rare values.</sub></p>

Then we did some damage. We took 200 genuine values of each quantity, rewrote them in every other unit it is commonly seen in, and repeated that for 73 pairs. Out of 14,600 planted errors, 10,671 came back with the right unit.

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/caught-light.svg">
  <img src="assets/caught-dark.svg" width="100%" alt="51 of 73 kinds of unit error are named at least 95 percent of the time and 17 are nearly always missed">
</picture>

The 17 kinds on the right are the honest part of that chart. A weight of 150 is ordinary in pounds and in kilograms, so no range can tell which one was meant. Some of the others were noticed only because 200 of them stood together. A single height in inches is noted as rare and nothing more.

<table>
<tr>
<td width="50%"><img src="assets/pressure.webp" width="100%" alt="160 brass rods between two red rings"><br><sub>160 station days of air pressure, between the eye of Typhoon Tip and a Mongolian winter.</sub></td>
<td width="50%"><img src="assets/mistakes.webp" width="100%" alt="73 columns on a brass table, some of them flat and red"><br><sub>The same 73 kinds of mistake as in the chart, tall where they were named and red where they slipped past.</sub></td>
</tr>
</table>

Checking a clean column of a million values takes 0.1 seconds on a laptop. When every one of them is wrong it takes several seconds, because each needs an explanation. All of these numbers are written by [showcase/evidence.py](showcase/evidence.py), and a test fails when this page disagrees with them.

## How a value is judged

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#2a1d33", "primaryTextColor": "#f4ecdf", "primaryBorderColor": "#dcb06a", "lineColor": "#b08a4e", "fontFamily": "Georgia"}}}%%
flowchart LR
    A[Your column] --> B[Convert to the canonical unit]
    B --> C{Inside the<br>impossible limits?}
    C -- no --> D[Try the other units<br>and a slipped decimal]
    D --> E[Error, with the reading<br>that would make sense]
    C -- yes --> F{Inside the<br>rare band?}
    F -- yes --> G[Nothing to say]
    F -- no --> H{Far outside, or<br>a crowd outside?}
    H -- no --> I[Noted as rare]
    H -- yes --> J[Unit questioned,<br>not an error]
```

## Where it falls short

This is a data quality tool and not a diagnosis. The rare band is not a clinical reference interval, and a value inside it can still belong to somebody who is very ill. No clinician has reviewed the medical limits yet, so read the sources of an entry before you rely on it.

The body and laboratory bands describe people living at home in the United States. A ward full of dialysis patients, an athletics squad or a village at 4,000 metres will have more rare values, and that is a fact about them and not a mistake. Children have their own entries for height, weight and body mass index only. The case reports were read as abstracts, not in full, and for the hottest survivor we could read only the title. The records for height and weight are those of Guinness World Records.

Two bands reach further than you might like. An adult height of 60 cm passes as rare because a man of 54.6 cm has lived, and a potassium of 20 passes because our limit is twice the most extreme case we read. We would sooner miss an error than accuse a patient of not existing.

The report prints the values it found, so think about where your logs go. Nothing leaves your machine.

## Add a quantity

There are 80 so far, 49 of them about people. One more takes a single file and about ten minutes, and [CONTRIBUTING.md](CONTRIBUTING.md) has the template. Ranges for children and for anything measured by a sensor would be especially welcome.

<table>
<tr>
<td width="68%"><img src="assets/registry.webp" width="100%" alt="Eighty pearls in six orbits around a glass sun"><br><sub>Eighty quantities in six domains.</sub></td>
<td width="32%"><img src="assets/phone.webp" width="100%" alt="The same walk on a phone"><br><sub>The page in <a href="docs">docs</a> fits a phone too.</sub></td>
</tr>
</table>

To rebuild everything on this page, run `python showcase/evidence.py`, `python showcase/figures.py` and `python showcase/record.py`. The survey data comes from the [National Center for Health Statistics](https://www.cdc.gov/nchs/nhanes/), the weather from [NOAA](https://www.ncei.noaa.gov/), the country figures from the [World Bank](https://data.worldbank.org/) and the towns from [GeoNames](https://www.geonames.org/), the last two under CC BY 4.0. The code is under the [MIT licence](LICENSE).
