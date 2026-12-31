"""Export a presentation from actual register entries. No fits or online dependencies."""

from analyse import *

dev = boundaries()
panels = ["one", "two", "uct300", "uct1000", "azg", "edax"]
frozen = {k: get(k + "-summary.json") for k in panels}
points = {}
for k, d in frozen.items():
    points[k] = {
        a: r["each"]
        for a, r in d.items()
        if a
        in [
            "rc",
            "six",
            "A",
            "learned",
            "cut20",
            "cut24",
            "cut28",
            "512",
            "head",
            "shared_cut",
            "context",
            "private",
        ]
    }
for h, c in enumerate(dev):
    for k in ["one", "two"]:
        known = {16: "rc", 20: "cut20", 24: "cut24", 28: "cut28", 32: "512"}
        if c["cut"] in known:
            assert points[k][known[c["cut"]]][h] == points[k]["learned"][h]
template = (root.parent / "layout.html.in").read_text()
(root.parent / "Boundary.html").write_text(
    template.replace("/*DATA*/", json.dumps([dev, points], separators=(",", ":")))
)
