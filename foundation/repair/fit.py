"""Acquisition using frozen strategy identities, not action identity."""

from common import out, load, write, digest
from collect import rows
from learners import teach, cycle
from pathlib import Path
import tempfile

cycle.exe = out / "repair"
modes = ("strict", "neutral", "relative", "alarm", "repair", "release")


def label(r, m):
    y = r["outcomes"]
    a, b = y[::2], y[1::2]
    margin = sum(b) - sum(a)
    if m == "strict":
        sign = 1 if margin > 0 else -1
    elif m == "reverse":
        sign = (margin < 0) - (margin > 0)
    elif m == "release":
        sign = 1 if margin < 0 else -1
    elif m == "alarm":
        sign = 1 if min(a) <= 0 else -1
    elif m == "repair":
        sign = int(min(b) == 1) - int(min(a) == 1)
    else:
        sign = (margin > 0) - (margin < 0)
    return dict(
        id=r["id"],
        features=r["features"],
        actions=[0, 1],
        outcomes=[int(sign < 0), int(sign > 0)] * 6,
    )


def evidence(h, m):
    if m in modes[:2]:
        batches = [b["rows"] for b in teach("o", h, "incremental").values()]
    else:
        r = rows(h)
        batches = [r[:512], r[512:]]
    panels = {}
    for k, batch in zip(("discovery", "qualification"), batches):
        cases = [label(r, m) for r in batch]
        panels[k] = dict(
            game="Othello", source=f"repair/{h}/{m}/{k}@{digest(cases)}", rows=cases
        )
    return panels


def acquire(h, m):
    dest = out / f"{h}-{m}"
    result = dest.with_suffix(".json")
    panels = evidence(h, m)
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=out) as temp:
            root = Path(temp)
            db = root / "state"
            pins = [cycle.run(db, "begin", data=panels)]
            steps = []
            for i in range(10):
                try:
                    r = cycle.run(db, "step")
                except RuntimeError as e:
                    if "no improving untried predicate" in str(e):
                        break
                    raise
                assert r["base"] == pins[-1] and r["discovery_gain"] > 0
                q = r["qualification"]
                assert r["accepted"] == (
                    q["net"] > 0 and q["improved"] + q["degraded"] >= 8
                )
                steps.append(r)
                pins.append(r["revision"])
            model = cycle.run(db, "export", "o")
            write(
                root / "snapshot.json",
                dict(model=model, steps=steps, pins=pins, source=digest(panels)),
            )
            root.rename(dest)
    fit = load(dest / "snapshot.json")
    assert fit["source"] == digest(panels)
    assert cycle.run(dest / "state", "export", "o") == fit["model"]
    assert sum(cycle.evaluate(fit["model"], panels["qualification"]["rows"])[1]) == sum(
        s["qualification"]["net"] for s in fit["steps"] if s["accepted"]
    )
    write(result, fit)
    print(h, m, len(fit["steps"]), sum(r["accepted"] for r in fit["steps"]))
    return digest(fit)


if __name__ == "__main__":
    write(
        out / "seal.json", {f"{h}-{m}": acquire(h, m) for h in range(6) for m in modes}
    )
