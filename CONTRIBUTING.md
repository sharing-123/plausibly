# Contributing

Most contributions are one new file, and it should take about ten minutes.

1. Copy the block in [registry/TEMPLATE.md](registry/TEMPLATE.md) into `registry/<domain>/<name>.yaml` and fill it in.
2. Run `python tools/build.py`. It checks the file and tells you in plain words what is missing.
3. Commit the YAML and the regenerated `src/plausibly/registry.json`, then open a pull request.

## What counts as impossible

An impossible limit needs one of four grounds. A `definition` settles it on paper, the way a share stops at 100 percent. So does `physics`. A `record` is the most extreme case ever verified, and the limit goes a little beyond it. A `documented` limit rests on an extreme case that nobody claims is the maximum, so it has to leave a factor of two, or explain its margin when ratios mean nothing on that scale.

If none of these fits, write `null`. An open end is honest and a guess is not. Read the source before you cite it and put the date in `read`.

## What counts as rare

The rare band holds the central 99 percent of a population you name in `population`. Bands from public data are computed by `tools/derive.py`, and `python tools/derive.py --check` recomputes them all. It downloads about 140 MB the first time.

## Working on the code

```
pip install -e ".[test]"
pytest
```

Every change to `check` needs one case that must be caught and one that must stay quiet. A genuine measurement reported as impossible is the worst bug this project can have, so please open an issue with the value and where it came from.
