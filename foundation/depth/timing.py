"""Compare original timing with a separate cold-cache regeneration of all 72 stages."""

from report import load, out
import json

stages = {}
for name in ["t-cpu", "t-cold"]:
    rows = [json.loads(s) for s in (out / f"{name}.jsonl").read_text().splitlines()]
    assert len(rows) == 72
    assert {tuple(r[:3]) for r in rows} == {
        (h, i, a)
        for h in range(6)
        for i in range(3, 7)
        for a in ["inherit", "equal", "priced"]
    }
    stages[name] = {
        a: sum(cpu + fit for h, i, arm, cpu, fit in rows if arm == a)
        for a in ["inherit", "equal", "priced"]
    }
    print(name, stages[name])
for a, t in stages["t-cpu"].items():
    assert load(out / "t-summary.json")["costs"][a]["cpu"] == t
