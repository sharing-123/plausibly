"""Load the public files behind the rare bands and the evidence. Downloads land in .cache."""

import csv
import io
import json
import tarfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

CACHE = Path(__file__).parents[1] / ".cache"
NHANES = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public"
GSOD = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/archive/2023.tar.gz"
GEONAMES = "https://download.geonames.org/export/dump/cities15000.zip"
WORLDBANK = "https://api.worldbank.org/v2"

# quantity: (file, column, youngest, oldest, column in the 2021 to 2023 cycle if it changed)
SURVEY = {
    "human.height.adult": ("BMX", "BMXHT", 20, 200),
    "human.height.child": ("BMX", "BMXHT", 2, 19),
    "human.weight.adult": ("BMX", "BMXWT", 20, 200),
    "human.weight.child": ("BMX", "BMXWT", 2, 19),
    "human.bmi.adult": ("BMX", "BMXBMI", 20, 200),
    "human.bmi.child": ("BMX", "BMXBMI", 2, 19),
    "human.waist.adult": ("BMX", "BMXWAIST", 20, 200),
    "human.hip.adult": ("BMX", "BMXHIP", 20, 200),
    "human.arm_circumference.adult": ("BMX", "BMXARMC", 20, 200),
    "human.upper_leg_length.adult": ("BMX", "BMXLEG", 20, 200),
    "human.blood_pressure.systolic": ("BPXO", "BPXOSY1", 20, 200),
    "human.blood_pressure.diastolic": ("BPXO", "BPXODI1", 20, 200),
    "human.heart_rate.resting": ("BPXO", "BPXOPLS1", 20, 200),
    "human.blood.sodium": ("BIOPRO", "LBXSNASI", 20, 200),
    "human.blood.potassium": ("BIOPRO", "LBXSKSI", 20, 200),
    "human.blood.chloride": ("BIOPRO", "LBXSCLSI", 20, 200),
    "human.blood.bicarbonate": ("BIOPRO", "LBXSC3SI", 20, 200),
    "human.blood.urea_nitrogen": ("BIOPRO", "LBXSBU", 20, 200),
    "human.blood.creatinine": ("BIOPRO", "LBXSCR", 20, 200),
    "human.blood.calcium": ("BIOPRO", "LBXSCA", 20, 200),
    "human.blood.phosphate": ("BIOPRO", "LBXSPH", 20, 200),
    "human.blood.glucose.random": ("BIOPRO", "LBXSGL", 20, 200),
    "human.blood.glucose.fasting": ("GLU", "LBXGLU", 20, 200),
    "human.blood.albumin": ("BIOPRO", "LBXSAL", 20, 200),
    "human.blood.protein.total": ("BIOPRO", "LBXSTP", 20, 200),
    "human.blood.bilirubin.total": ("BIOPRO", "LBXSTB", 20, 200),
    "human.blood.alt": ("BIOPRO", "LBXSATSI", 20, 200),
    "human.blood.ast": ("BIOPRO", "LBXSASSI", 20, 200),
    "human.blood.alkaline_phosphatase": ("BIOPRO", "LBXSAPSI", 20, 200),
    "human.blood.uric_acid": ("BIOPRO", "LBXSUA", 20, 200),
    "human.blood.cholesterol.total": ("TCHOL", "LBXTC", 20, 200),
    "human.blood.cholesterol.hdl": ("HDL", "LBDHDD", 20, 200),
    "human.blood.cholesterol.ldl": ("TRIGLY", "LBDLDL", 20, 200),
    "human.blood.triglycerides": ("TRIGLY", "LBXTR", 20, 200, "LBXTLG"),
    "human.blood.hba1c": ("GHB", "LBXGH", 20, 200),
    "human.blood.hemoglobin": ("CBC", "LBXHGB", 20, 200),
    "human.blood.hematocrit": ("CBC", "LBXHCT", 20, 200),
    "human.blood.leukocytes": ("CBC", "LBXWBCSI", 20, 200),
    "human.blood.platelets": ("CBC", "LBXPLTSI", 20, 200),
    "human.blood.erythrocytes": ("CBC", "LBXRBCSI", 20, 200),
    "human.blood.mcv": ("CBC", "LBXMCVSI", 20, 200),
    "human.blood.ferritin": ("FERTIN", "LBXFER", 20, 200),
    "human.blood.crp": ("HSCRP", "LBXHSCRP", 20, 200),
}
INDICATORS = {
    "economy.inflation.annual": "FP.CPI.TOTL.ZG",
    "economy.unemployment": "SL.UEM.TOTL.ZS",
    "economy.gini": "SI.POV.GINI",
    "economy.gdp_per_capita": "NY.GDP.PCAP.CD",
    "economy.lending_rate": "FR.INR.LEND",
    "economy.population_growth": "SP.POP.GROW",
    "economy.tax_revenue": "GC.TAX.TOTL.GD.ZS",
    "population.life_expectancy": "SP.DYN.LE00.IN",
    "population.fertility_rate": "SP.DYN.TFRT.IN",
    "population.infant_mortality": "SP.DYN.IMRT.IN",
    "geography.population_density": "EN.POP.DNST",
    "geography.area.country": "AG.SRF.TOTL.K2",
}


def fetch(url, name):
    path = CACHE / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        urllib.request.urlretrieve(url, part)
        part.replace(path)
    return path


def nhanes(quantity, cycle, ages=None):
    """Values and survey weights. The cycle is "2017" (2017 to March 2020) or "2021" (2021 to 2023)."""
    file, column, low, high, *renamed = SURVEY[quantity]
    low, high = ages or (low, high)
    if cycle == "2021" and renamed:
        column = renamed[0]
    name = "P_{}.xpt" if cycle == "2017" else "{}_L.xpt"
    table, people = (
        pd.read_sas(fetch(f"{NHANES}/{cycle}/DataFiles/{name.format(f)}", f"nhanes/{name.format(f)}"))
        for f in (file, "DEMO")
    )
    fasting = [c for c in table if c.startswith("WTSAF")]
    keep = people[["SEQN", "RIDAGEYR", "WTMECPRP" if cycle == "2017" else "WTMEC2YR"]]
    table = table[["SEQN", column, *fasting]].merge(keep, on="SEQN")
    table = table[table.RIDAGEYR.between(low, high) & table[column].notna()]
    return table[column].to_numpy(float), table[fasting[0] if fasting else keep.columns[-1]].fillna(0).to_numpy(float)


def worldbank(quantity):
    code = INDICATORS[quantity]
    countries = json.loads(fetch(f"{WORLDBANK}/country?format=json&per_page=400", "wb/countries.json").read_bytes())[1]
    real = {c["id"] for c in countries if c["region"]["value"] != "Aggregates"}
    url = f"{WORLDBANK}/country/all/indicator/{code}?format=json&per_page=20000&date=1990:2023"
    rows = json.loads(fetch(url, f"wb/{code}.json").read_bytes())[1]
    return np.array([r["value"] for r in rows if r["value"] is not None and r["countryiso3code"] in real], float)


def city_elevation():
    with zipfile.ZipFile(fetch(GEONAMES, "geo/cities.zip")) as z:
        lines = z.read("cities15000.txt").decode("utf8").splitlines()
    values = np.array([int(line.split("\t")[16]) for line in lines], float)
    return values[values != -9999]


def weather(remainder):
    """One station in ten. The band uses remainder 0 and the evidence uses remainder 5."""
    saved = CACHE / f"gsod_{remainder}.pkl"
    if saved.exists():
        return pd.read_pickle(saved)
    columns = ["TEMP", "DEWP", "SLP", "WDSP", "GUST", "PRCP", "VISIB", "SNDP"]
    rows = []
    with tarfile.open(fetch(GSOD, "gsod2023.tar.gz"), "r|gz") as tar:
        for i, member in enumerate(tar):
            if i % 10 == remainder:
                text = io.StringIO(tar.extractfile(member).read().decode("utf8"))
                rows += [[row[c] for c in columns] for row in csv.DictReader(text)]
    raw = pd.DataFrame(rows, columns=columns).astype(float)
    raw = raw.mask(raw.isin([99.99, 999.9, 9999.9]))
    celsius = lambda f: (f - 32) / 1.8
    knots = 1852 / 3600
    temp, dew = celsius(raw.TEMP), celsius(raw.DEWP)
    vapour = lambda t: np.exp(17.625 * t / (243.04 + t))
    out = pd.DataFrame(
        {
            "weather.air_temperature": temp,
            "weather.dew_point": dew,
            "weather.pressure.sea_level": raw.SLP,
            "weather.wind_speed": raw.WDSP * knots,
            "weather.wind_gust": raw.GUST * knots,
            "weather.precipitation.daily": raw.PRCP * 25.4,
            "weather.visibility": raw.VISIB * 1.609344,
            "weather.snow_depth": raw.SNDP * 2.54,
            "weather.relative_humidity": 100 * vapour(dew) / vapour(temp),
        }
    )
    out.to_pickle(saved)
    return out
