"""Research-only rerun of original mechanisms. Fail closed on any change."""

from pathlib import Path
import sys
import tempfile

sys.path.insert(0, "search-study/consume")
import node305

with tempfile.TemporaryDirectory() as d:
    node305.study = Path(d)  # skip optional exhibit emission
    node305.generate()
import decision
import shutil

with tempfile.TemporaryDirectory() as d:
    decision.study = Path(d)
    shutil.copyfile("search-study/consume/decision.in", decision.study / "decision.in")
    decision.run()
    assert (decision.study / "decision.html").read_bytes() == Path(
        "othello-web/v1/exhibits/decision.html"
    ).read_bytes()
