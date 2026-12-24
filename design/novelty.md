# What already exists

Checked on 24 December 2026. The name `plausibly` was free on PyPI, and the only GitHub projects using it were a CMS plugin and a few watchfaces and mods.

The closest tool is clinops 0.7.1. It ships 37 clinical bounds, which its own source says were chosen by the authors and do not come from a published source. We ran it on `examples/patients.csv`. Its default action turned a height of 1.72 into 30.0 cm, and two glucose values recorded in mmol/L passed without comment.

| Tool | How it was checked | Ranges | Source per range | Impossible kept apart from rare | Names the likely unit |
|---|---|---|---|---|---|
| clinops 0.7.1 | installed and run | 37, clinical | none | no | only with a unit column |
| clifpy | wheel unpacked, config read | ICU tables in the CLIF schema | none in the YAML | no | no |
| OHDSI DataQualityDashboard | concept file for CDM 5.3, 5.4 and 5.5 parsed | 9 rows over 4 concepts | notes column empty | no | checks a unit concept |
| ehrapy | wheel unpacked, not run | 432 line table of lab reference intervals | one textbook table | reference intervals only | no |
| biv | README read | supplied by the user, plus growth chart z-scores | growth charts only | no | warnings for z-scores |
| LabGuard | README read | 10 | none | no | no |

clinops clips a value outside a bound somebody chose. plausibly says which bound was crossed, where that bound was published, and that 1.72 is most likely 172 cm written in metres.
