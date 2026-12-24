"""The notebook has to keep working when the package changes."""

import json
from pathlib import Path

import pytest

NOTEBOOK = Path(__file__).parents[1] / "plausibly.ipynb"


@pytest.mark.skipif(not NOTEBOOK.exists(), reason="the notebook is not part of the source archive")
def test_every_cell_runs(capsys):
    pytest.importorskip("matplotlib").use("Agg")
    pytest.importorskip("IPython")
    pytest.importorskip("pandera")
    scope = {}
    for cell in json.loads(NOTEBOOK.read_text("utf8"))["cells"]:
        code = "".join(cell["source"])
        if cell["cell_type"] == "code" and not code.startswith("%") and "\n!" not in code:
            exec(code, scope)  # noqa: S102
    assert scope["plausibly"].check(scope["fixed"], scope["columns"]).ok
    assert not scope["report"].ok
