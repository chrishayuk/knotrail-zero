"""Each acquisition and export runs in a new process against the same graph."""

from evidence import file, blocks, histories, games, load, write, lab
import sys

sys.path.insert(0, "foundation/two")
from train import cycle
from world import names
import json
from hashlib import sha256
import tempfile
from pathlib import Path

methods = ["distilled", "flat", "refute", "incremental"]


def teach(g, h, method):
    panels = {}
    for name, indices in [
        ("discovery", range(16)),
        ("qualification", range(16, blocks)),
    ]:
        rows = []
        for j in indices:
            for r in load(file(g, h, j)):
                y = r["outcomes"]
                if method == "incremental":
                    rows.append(r)
                    continue
                a, b = y[::2], y[1::2]
                # Six equal copies encode one binary preference at fixed row weight.
                flag = min(a) <= 0 if method == "refute" else sum(b) > sum(a)
                rows.append(dict(r, outcomes=[int(not flag), int(flag)] * 6))
        digest = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        panels[name] = dict(
            game=names[g], source=f"night/{g}/{h}/{name}@{digest}", rows=rows
        )
    return panels


def trial(g, h, method, panels):
    base = lab / f"{g}{h}-{method}"
    pins = []
    steps = []
    programs = []
    with tempfile.TemporaryDirectory(dir=lab) as d:
        db = Path(d) / "state"
        pins.append(cycle.run(db, "begin", data=panels))
        programs.append(cycle.run(db, "export", g))
        for i in range(10):
            try:
                r = cycle.run(db, "step")
            except RuntimeError as e:
                if "no improving untried predicate" in str(e):
                    break
                raise
            assert r["base"] == pins[-1]
            pin = r["revision"]
            if method == "flat" and r["accepted"]:
                pin = cycle.run(db, "change", i, "false", "true")
            m = cycle.run(db, "export", g)
            assert len(m["entries"]) == i + 1
            if method == "flat":
                assert all(e["rule"]["parent"] is None for e in m["entries"])
            programs.append(m)
            steps.append(r)
            pins.append(pin)
        if not base.exists():
            Path(d).rename(base)
    assert cycle.run(base / "state", "export", g) == programs[-1]
    return dict(pins=pins, steps=steps, programs=programs)


def frozen(g, h, m):
    return lab / f"{g}{h}-{m}.json"


if __name__ == "__main__":
    receipt = {}
    for h in range(histories):
        for g in games:
            for m in methods:
                f = frozen(g, h, m)
                if not f.exists():
                    result = trial(g, h, m, teach(g, h, m))
                    write(f, result)
                receipt[f.name] = sha256(f.read_bytes()).hexdigest()
                print(f, sum(t["accepted"] for t in load(f)["steps"]), flush=True)
    write(lab / "sealed.json", receipt)
