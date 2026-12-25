# Changelog

## Unreleased

No limit cites Wikipedia any more. Each of those entries now points to the agency, the data file or the paper behind the number, and a few numbers moved with it.

The limit for daily mean wind speed is 100 m/s instead of 55. NOAA has a day of 49.2 m/s on Mount Washington, more than the record we had relied on, and there were windier days before that file begins. The body mass index limit stays at 280, but it now rests on the heaviest person on record, because we could not trace the higher index we had quoted to a medical source.

## 0.1.0

First version. It holds 80 quantities, each in a YAML file with its sources, and a `check` that keeps impossible values apart from rare ones and names the unit that would explain them. Limits can be exported to Pandera, Great Expectations, SQL and JSON Schema.
