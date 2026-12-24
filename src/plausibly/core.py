"""Hold columns against the registry."""

import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .registry import plain, resolve

FAR = 3  # how many times past the rare band a possible value must lie before its unit is questioned
CROWD = 0.025  # or the share of a column beyond one end of the band, where one value in 200 is expected
SHOWN = 5  # rows listed per line of the printed report
STEP = 2.5  # a crowd says little about units closer than this, since illness moves values that far


@dataclass
class Guess:
    """A unit, or a slipped decimal point, that would turn the values into ordinary ones."""

    unit: str | None
    rows: list
    values: list
    readings: list


@dataclass
class Column:
    column: object
    quantity: object
    unit: str
    count: int
    unreadable: list
    impossible: list
    rare: list
    guesses: list = field(default_factory=list)
    questioned: list = field(default_factory=list)
    whole_column: str | None = None
    values: dict = field(default_factory=dict, repr=False)


def _inside(values, low, high):
    return (values >= (-np.inf if low is None else low)) & (values <= (np.inf if high is None else high))


def _numbers(series, name):
    if isinstance(series, pd.DataFrame):
        raise ValueError(f"There are {series.shape[1]} columns called {name!r}. Rename them so that one can be chosen.")
    if (
        series.dtype == bool
        or pd.api.types.is_datetime64_any_dtype(series)
        or pd.api.types.is_timedelta64_dtype(series)
    ):
        raise TypeError(f"Column {name!r} holds {series.dtype}, not numbers.")
    if isinstance(series.dtype, pd.CategoricalDtype):
        series = series.astype(object)
    numbers = pd.to_numeric(series, errors="coerce").astype("Float64").to_numpy(float, na_value=np.nan)
    return numbers, (np.isnan(numbers) & series.notna().to_numpy())


def _guess(q, unit, raw, rows):
    """Explain rows by another unit, trying ordinary readings before merely possible ones."""
    guesses, left = [], np.array(rows, int)
    others = [u for u in q.units if u != unit]
    ordinary = q.rare_low is not None
    bands = [(q.rare_low, q.rare_high)] if ordinary else []
    if q.low is not None and q.high is not None:
        bands.append((q.low, q.high))
    for band in bands:
        fits = {u: left[_inside(q.convert(raw[left], u), *band)] for u in others}
        if band != bands[0]:  # a possible reading is weak evidence, so accept it only when no other unit competes
            claimed, times = np.unique(np.concatenate([*fits.values(), left[:0]]), return_counts=True)
            fits = {u: np.intersect1d(hit, claimed[times == 1]) for u, hit in fits.items()}
        for u in sorted(fits, key=lambda u: -len(fits[u])):
            hit = np.intersect1d(fits[u], left)
            if len(hit):
                guesses.append(Guess(u, hit.tolist(), raw[hit].tolist(), q.convert(raw[hit], u).tolist()))
                left = np.setdiff1d(left, hit)
    if ordinary:
        for shift in (10, 0.1):
            moved = q.convert(raw[left] * shift, unit)
            hit = left[_inside(moved, q.rare_low, q.rare_high)]
            if len(hit):
                guesses.append(Guess(None, hit.tolist(), raw[hit].tolist(), q.convert(raw[hit] * shift, unit).tolist()))
                left = np.setdiff1d(left, hit)
    return guesses


def _check(name, series, spec):
    q, unit = resolve(spec)
    raw, unreadable = _numbers(series, name)
    present = ~np.isnan(raw)
    values = q.convert(raw, unit)
    impossible = present & (~_inside(values, q.low, q.high) | np.isinf(raw))
    usual = _inside(values, q.rare_low, q.rare_high)
    rare = present & ~impossible & ~usual
    out = Column(
        name, q, unit, int(present.sum()), *(np.flatnonzero(m).tolist() for m in (unreadable, impossible, rare))
    )
    out.values = dict(zip(out.impossible + out.rare, raw[out.impossible + out.rare].tolist(), strict=True))
    out.guesses = _guess(q, unit, raw, out.impossible)
    finite = raw[present & np.isfinite(raw)]
    if q.rare_low is None:
        if unit == "%" and "1" in q.units and len(finite) >= 5 and 0 < finite.max() <= 1:
            out.whole_column = "1"
        return out
    if len(finite) >= 5 and usual[present].mean() < 0.5:
        shares = {u: _inside(q.convert(finite, u), q.rare_low, q.rare_high).mean() for u in q.units if u != unit}
        best = max(shares, key=shares.get, default=None)
        if best and shares[best] >= 0.9:
            out.whole_column = best
    if q.rare_low > 0 and q.unit != "Cel":  # ratios mean nothing on the Celsius scale
        far = rare & ((values < q.rare_low / FAR) | (values > q.rare_high * FAR))
        out.questioned = [g for g in _guess(q, unit, raw, np.flatnonzero(far)) if g.unit and _all_usual(q, g)]
        told = {r for g in out.questioned for r in g.rows}
        for side in (rare & (values < q.rare_low), rare & (values > q.rare_high)):
            crowd = np.array([r for r in np.flatnonzero(side) if r not in told], int)
            if side.sum() >= 5 and side.sum() / out.count >= CROWD:
                out.questioned += _crowd(q, unit, raw, crowd)
    return out


def _crowd(q, unit, raw, rows):
    """Question values just past the band when there are many and one unit makes most of them ordinary."""
    for other, (factor, _) in q.units.items():
        ratio = factor / q.units[unit][0]
        if other == unit or not (ratio >= STEP or ratio <= 1 / STEP) or not len(rows):
            continue
        hit = rows[_inside(q.convert(raw[rows], other), q.rare_low, q.rare_high)]
        if len(hit) >= 0.8 * len(rows):
            return [Guess(other, hit.tolist(), raw[hit].tolist(), q.convert(raw[hit], other).tolist())]
    return []


def _all_usual(q, guess):
    return bool(_inside(np.array(guess.readings), q.rare_low, q.rare_high).all())


@dataclass
class Report:
    columns: list
    index: object
    first_line: int | None = None  # the CLI counts lines of the file instead of index labels

    @property
    def ok(self):
        """True when nothing is impossible. Rare values and questioned units do not count."""
        return not any(c.impossible for c in self.columns)

    def _label(self, row):
        return row + self.first_line if self.first_line else self.index[row]

    def to_frame(self):
        """One line per value worth looking at."""
        rows = []
        for c in self.columns:
            told = {r: (g, v) for g in c.guesses + c.questioned for r, v in zip(g.rows, g.readings, strict=True)}
            for kind, positions in (("impossible", c.impossible), ("rare", c.rare)):
                for r in positions:
                    guess, reading = told.get(r, (None, None))
                    unit = guess and (guess.unit or "decimal point")
                    rows.append((c.column, self._label(r), c.values[r], kind, c.quantity.id, unit, reading))
        names = ["column", "row", "value", "kind", "quantity", "likely_unit", "likely_value"]
        return pd.DataFrame(rows, columns=names)

    def to_dict(self):
        out = {"ok": self.ok, "columns": []}
        for c in self.columns:
            guesses = [
                {
                    "unit": g.unit,
                    "slipped_decimal": g.unit is None,
                    "rows": [self._label(r) for r in g.rows],
                    "values": g.values,
                    "readings": g.readings,
                }
                for g in c.guesses + c.questioned
            ]
            out["columns"].append(
                {
                    "column": c.column if isinstance(c.column, (str, int)) else str(c.column),
                    "quantity": c.quantity.id,
                    "unit": c.unit,
                    "count": c.count,
                    "unreadable": [self._label(r) for r in c.unreadable],
                    "impossible": [{"row": self._label(r), "value": c.values[r]} for r in c.impossible],
                    "rare": [{"row": self._label(r), "value": c.values[r]} for r in c.rare],
                    "whole_column_unit": c.whole_column,
                    "guesses": guesses,
                }
            )
        return out

    def to_json(self):
        clean = lambda x: str(x) if isinstance(x, float) else getattr(x, "item", x.__str__)()
        return json.dumps(_finite(self.to_dict()), default=clean, ensure_ascii=False, indent=2)

    def __str__(self):
        parts = [t for t in map(self._text, self.columns) if t]
        checked = sum(c.count for c in self.columns)
        rare = {
            str(c.column): len(c.rare) - sum(len(g.rows) for g in c.questioned)
            for c in self.columns
            if not c.whole_column
        }
        rare = {k: n for k, n in rare.items() if n > 0}
        if not parts:
            parts.append(f"Nothing impossible in {checked:,} {'value' if checked == 1 else 'values'}.")
        if rare:
            listed = ", ".join(f"{n:,} in {k}" for k, n in rare.items())
            parts.append(f"Rare but possible, so not counted as errors: {listed}.")
        return "\n\n".join(parts)

    __repr__ = __str__

    def _text(self, c):
        q, unit = c.quantity, plain(c.unit)
        where = "line" if self.first_line else "row"
        lines = []
        if c.whole_column:
            lines.append(
                f"  Nearly the whole column looks like {plain(c.whole_column)}. Map it to {q.id}@{c.whole_column} if so."
            )
        if c.impossible:
            low, high = q.express(q.low, c.unit), q.express(q.high, c.unit)
            verb = "values is" if len(c.impossible) == 1 else "values are"
            limits = " or ".join(
                f"{word} {x:g}" for word, x in (("below", low), ("above", high)) if x is not None
            )  # fmt: skip
            lines.append(
                f"  {len(c.impossible):,} of {c.count:,} {verb} impossible, meaning {limits or 'not finite'} {unit}"
            )
            explained = {r for g in c.guesses for r in g.rows}
            lines += [self._line(g, where, q) for g in c.guesses]
            rest = [r for r in c.impossible if r not in explained]
            if rest:
                lines.append(
                    f"    {self._where(rest, where)}  {_some([c.values[r] for r in rest])}, no unit explains it"
                )
            sources = {b["source"]: None for b in q.raw["impossible"].values() if b and "source" in b}
            lines += [f"    limit from {q.raw['sources'][s]['url']}" for s in sources]
        if c.questioned and not c.whole_column:
            n = sum(len(g.rows) for g in c.questioned)
            lines.append(
                f"  {n:,} of {c.count:,} {'values is' if n == 1 else 'values are'} possible, but the unit looks wrong"
            )
            lines += [self._line(g, where, q) for g in c.questioned]
        if c.unreadable:
            lines.append(f"  {len(c.unreadable):,} could not be read as numbers, {self._where(c.unreadable, where)}")
        return "\n".join([f"{c.column}  ({q.title}, {unit})", *lines]) if lines else ""

    def _where(self, rows, word):
        more = f" and {len(rows) - SHOWN:,} more" if len(rows) > SHOWN else ""
        return f"{word}{'s' if len(rows) > 1 else ''} {', '.join(str(self._label(r)) for r in rows[:SHOWN])}{more}"

    def _line(self, g, where, q):
        cause = f"if written in {plain(g.unit)}" if g.unit else "if the decimal point slipped"
        return (
            f"    {self._where(g.rows, where)}  {_some(g.values)} would be {_some(g.readings)} {plain(q.unit)} {cause}"
        )


def _some(values):
    return ", ".join(f"{x:.4g}" for x in values[:SHOWN]) + (" ..." if len(values) > SHOWN else "")


def _finite(x):
    if isinstance(x, dict):
        return {k: _finite(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_finite(v) for v in x]
    return str(x) if isinstance(x, float) and not np.isfinite(x) else x


def check(df, columns):
    """Compare columns of a DataFrame with the registry and return a Report.

    `columns` maps a column name to a quantity, such as {"height": "human.height.adult"}.
    Add the unit when the data is not in the canonical one, as in "human.height.adult@m".
    The DataFrame is never changed.
    """
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise KeyError(
            f"The data has no column {', '.join(map(repr, missing))}. It has {', '.join(map(repr, df.columns))}."
        )
    return Report([_check(name, df[name], spec) for name, spec in columns.items()], df.index)
