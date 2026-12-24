"""Propose a quantity for each column. The proposal is never applied for you."""

import re
from dataclasses import dataclass

import numpy as np

from .core import _inside, _numbers
from .registry import SPELLINGS, quantities

LOOSE = {re.sub(r"\W", "", k).lower(): v for k, v in SPELLINGS.items()} | {
    "mgdl": "mg/dL", "mmoll": "mmol/L", "gdl": "g/dL", "gl": "g/L", "umoll": "umol/L", "kmh": "km/h", "ms": "m/s",
}  # fmt: skip


@dataclass(frozen=True)
class Suggestion:
    column: object
    quantity: str
    confidence: float

    def __str__(self):
        return f"{self.column}={self.quantity}  ({self.confidence:.0%} sure)"


def _words(name):
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", str(name))
    return [w for w in re.split(r"[\W_]+", name.lower()) if w]


def _score(q, words, values):
    joined = "_".join(words)
    best = 0
    for alias in q.raw["aliases"]:
        parts = alias.lower().split("_")
        if alias.lower() == joined:
            best = 1
        elif len(alias) > 1 and set(parts) <= set(words):
            best = max(best, 0.55 + 0.35 * len(parts) / len(words))
    if not best:
        return 0, q.unit
    named = {LOOSE.get(w, w) for w in [*words, "".join(words[-2:])]}
    share = {}
    for unit in q.units:
        canonical = q.convert(values, unit)
        low = q.low if q.rare_low is None else q.rare_low
        high = q.high if q.rare_high is None else q.rare_high
        share[unit] = _inside(canonical, low, high).mean() if len(values) else 0.5
    # The canonical unit wins unless the name or the data clearly says otherwise.
    unit = max(share, key=lambda u: share[u] + 0.3 * (u in named) + 0.2 * (u == q.unit))
    return best * (0.4 + 0.6 * share[unit]), unit


def suggest(df, at_least=0.5):
    """The best quantity for each column whose name and values both fit, most certain first."""
    out = []
    for i, name in enumerate(df.columns):
        try:
            values, _ = _numbers(df.iloc[:, i], name)
        except TypeError:
            continue
        values = values[np.isfinite(values)]
        if not len(values) and len(df):
            continue
        words = _words(name)
        scored = [(*_score(q, words, values), q) for q in quantities().values()]
        score, unit, q = max(scored, key=lambda s: s[0])
        if score >= at_least:
            out.append(Suggestion(name, q.id if unit == q.unit else f"{q.id}@{unit}", round(float(score), 2)))
    return sorted(out, key=lambda s: -s.confidence)
