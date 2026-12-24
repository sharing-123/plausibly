"""Hand the limits to tools that already run in your pipeline. Only impossible values fail there."""

from .registry import resolve


def _limits(columns):
    for name, spec in columns.items():
        q, unit = resolve(spec)
        yield name, q, *(q.express(x, unit) for x in (q.low, q.high, q.rare_low, q.rare_high))


def to_pandera(columns):
    """A pandera DataFrameSchema. Impossible values fail, rare ones raise a SchemaWarning."""
    import pandera.pandas as pa

    schema = {}
    for name, q, low, high, rare_low, rare_high in _limits(columns):
        checks = [pa.Check.ge(low, error=f"impossible {q.id}")] if low is not None else []
        checks += [pa.Check.le(high, error=f"impossible {q.id}")] if high is not None else []
        if rare_low is not None:
            checks.append(pa.Check.in_range(rare_low, rare_high, raise_warning=True, error=f"rare {q.id}"))
        schema[name] = pa.Column(checks=checks, nullable=True)
    return pa.DataFrameSchema(schema)


def to_great_expectations(columns):
    """Expectation configurations, ready for ExpectationSuite(name=..., expectations=...)."""
    return [
        {
            "type": "expect_column_values_to_be_between",
            "kwargs": {"column": name, "min_value": low, "max_value": high},
            "meta": {"plausibly": q.id, "rare_below": rare_low, "rare_above": rare_high},
        }
        for name, q, low, high, rare_low, rare_high in _limits(columns)
        if low is not None or high is not None
    ]


def to_sql(columns):
    """CHECK constraints, one per line. A NULL passes, as it does in any CHECK."""
    out = []
    for name, _, low, high, *_ in _limits(columns):
        column = '"' + str(name).replace('"', '""') + '"'
        tests = [f"{column} {op} {x!r}" for op, x in ((">=", low), ("<=", high)) if x is not None]
        if tests:
            out.append(f"CHECK ({' AND '.join(tests)})")
    return ",\n".join(out)


def to_json_schema(columns):
    """A JSON Schema for one record."""
    properties = {}
    for name, q, low, high, rare_low, rare_high in _limits(columns):
        rule = {"type": ["number", "null"], "description": q.title}
        rule |= {k: x for k, x in (("minimum", low), ("maximum", high)) if x is not None}
        if rare_low is not None:
            rule["x-rare"] = [rare_low, rare_high]
        properties[str(name)] = rule
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "properties": properties}
