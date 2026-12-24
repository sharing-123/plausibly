Copy this into `registry/<domain>/<name>.yaml`. The id is the path with dots.

```yaml
id: human.blood.magnesium
title: Magnesium, serum
unit: mg/dL                       # a UCUM code
population: Adults aged 20 and over, any health status.
impossible:
  below:
    limit: 0
    basis: definition             # definition, physics, record or documented
    why: A concentration cannot be negative.
  above: null                     # leave it open when you cannot defend a number
rare: null                        # or below, above, central, n and source
also_seen_in:
- unit: mmol/L
  factor: 2.4305                  # canonical = value * factor + offset
aliases: [magnesium, mg]
sources: {}
reviewed: '2026-12-24'
```
