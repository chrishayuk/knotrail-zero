"""Build an offline recorded intervention and ten-lesson experiment."""

from forks import read, prev, dest
from panel import apply
import json
from pathlib import Path

case = read(prev / "cuts/joint.gz")
b = list(case["start"])
apply(b, "B", 14)
apply(b, "W", 61)
ms, values = case["records"]["".join(b)]
assert ms == [11, 24]
events = read(dest / "restoration.json")
assert events[0]["tip"] == events[2]["tip"] == events[3]["tip"]
assert events[0]["digest"] == events[2]["digest"] == events[3]["digest"]
d = dict(
    board=b,
    scores=values,
    events=events,
    outcomes=[t[1] for t in case["expected"]],
    curve=read(dest / "exchange/summary.json"),
)
here = Path(__file__).parent
page = (
    (here / "view.template")
    .read_text()
    .replace("__RECORD__", json.dumps(d, separators=(",", ":")))
)
(here / "Forks.html").write_text(page)
