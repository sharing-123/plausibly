"""The quantities and the arithmetic between their units."""

import json
from dataclasses import dataclass
from difflib import get_close_matches
from functools import cache
from importlib.resources import files

SPELLINGS = {
    "°C": "Cel", "C": "Cel", "degC": "Cel", "celsius": "Cel",
    "°F": "[degF]", "F": "[degF]", "degF": "[degF]", "fahrenheit": "[degF]",
    "in": "[in_i]", "inch": "[in_i]", "ft": "[ft_i]", "lb": "[lb_av]", "lbs": "[lb_av]",
    "mph": "[mi_i]/h", "kn": "[kn_i]", "knots": "[kn_i]", "mi": "[mi_i]", "mmHg": "mm[Hg]", "inHg": "[in_i'Hg]",
    "years": "a", "months": "mo", "fraction": "1", "bpm": "/min", "percent": "%", "µmol/L": "umol/L",
}  # fmt: skip
PLAIN = {
    "Cel": "°C", "[degF]": "°F", "[in_i]": "in", "[ft_i]": "ft", "[lb_av]": "lb", "[mi_i]/h": "mph", "[kn_i]": "knots",
    "[mi_i]": "mi", "[mi_i]2": "square miles", "mm[Hg]": "mmHg", "[in_i'Hg]": "inHg", "a": "years", "mo": "months",
    "1": "a fraction", "/min": "per minute", "[pH]": "pH", "{score}": "points",
}  # fmt: skip


@dataclass(frozen=True)
class Quantity:
    id: str
    title: str
    unit: str
    low: float | None
    high: float | None
    rare_low: float | None
    rare_high: float | None
    units: dict
    raw: dict

    def unit_name(self, text):
        """The UCUM code for a unit this quantity can be written in."""
        code = text if text in self.units else SPELLINGS.get(text, text)
        if code not in self.units:
            raise ValueError(f"{self.id} is not recorded in {text!r}. Known units are {', '.join(self.units)}.")
        return code

    def convert(self, values, unit):
        """Bring values written in `unit` to the canonical unit."""
        factor, offset = self.units[unit]
        return values * factor + offset

    def express(self, value, unit):
        """The opposite of convert, for a single limit that may be None."""
        if value is None:
            return None
        factor, offset = self.units[unit]
        return float(f"{(value - offset) / factor:.10g}")


@cache
def quantities():
    """Every quantity in the registry, keyed by id."""
    out = {}
    for name, raw in json.loads(files(__package__).joinpath("registry.json").read_text("utf8")).items():
        low, high = raw["impossible"]["below"], raw["impossible"]["above"]
        rare = raw["rare"] or {"below": None, "above": None}
        units = {raw["unit"]: (1, 0)}
        units |= {u["unit"]: (u["factor"], u.get("offset", 0)) for u in raw.get("also_seen_in", [])}
        out[name] = Quantity(
            name, raw["title"], raw["unit"], low and low["limit"], high and high["limit"],
            rare["below"], rare["above"], units, raw,
        )  # fmt: skip
    return out


def resolve(text):
    """Split "human.height.adult@m" into the quantity and the unit the data is written in."""
    name, _, unit = str(text).partition("@")
    known = quantities()
    if name not in known:
        near = get_close_matches(name, known, 3, 0.5)
        hint = f" Did you mean {', '.join(near)}?" if near else ""
        raise ValueError(f"There is no quantity called {name!r}.{hint}")
    return known[name], known[name].unit_name(unit) if unit else known[name].unit


def plain(unit):
    return PLAIN.get(unit, unit)
