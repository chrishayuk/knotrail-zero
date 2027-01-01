"""Render only signed estimates and the independently measured aggregate behaviours."""

from pathlib import Path
import gzip
import json

base = Path(__file__).resolve().parent


def render():
    panels = json.load(gzip.open(base / "results/crossed.gz"))["fits"]
    outcomes = json.loads((base / "results/reuse.json").read_text())["source"][-1]
    result = dict(matrix=[f["margin"] for f in panels], evaluation=outcomes)
    (base / "Trust.html").write_text(
        (base / "view.template").read_text().replace("DATAGOESHERE", json.dumps(result))
    )


if __name__ == "__main__":
    render()
