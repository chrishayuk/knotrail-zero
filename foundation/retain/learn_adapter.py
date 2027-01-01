"""Use the same positive nomination, support and Learn qualification as Repair."""

import sys
from pathlib import Path

sys.path.insert(0, "foundation/repair")
from common import digest, load, write
import learners
from world import names
from qualification import candidate as candidate

lab = Path("work/retain")
res = Path("foundation/retain/results")
learners.lab = lab
learners.cycle.exe = Path("work/repair2/repair")


def train(g, h, role, rows):
    panels = {}
    for k, b in zip(("discovery", "qualification"), (rows[:512], rows[512:])):
        assert len(b) == (512 if k == "discovery" else 256)
        panels[k] = dict(
            game=names[g], source=f"retain/{g}/{h}/{role}/{k}@{digest(b)}", rows=b
        )
    name = f"{g}{h}-{role}"
    store = lab / (name + ".gz")
    if not store.exists():
        data = learners.trial(g, h, role, panels)
        write(
            store,
            dict(
                source=digest(panels),
                pins=data["pins"],
                steps=data["steps"],
                model=data["programs"][-1],
            ),
        )
    fit = load(store)
    assert fit["source"] == digest(panels)
    assert learners.cycle.run(lab / name / "state", "export", g) == fit["model"]
    for s in fit["steps"]:
        q = s["qualification"]
        assert s["accepted"] == (q["net"] > 0 and q["improved"] + q["degraded"] >= 8)
    print(name, len(fit["steps"]), sum(s["accepted"] for s in fit["steps"]))
    return fit


def check_load():
    import os
    import shutil
    import subprocess
    import time

    for _ in range(60):
        if (lab / "STOP").exists():
            raise SystemExit("stop requested")
        if (
            os.getloadavg()[0] < 16
            and shutil.disk_usage(".").free > 40 * 2**30
            and int(
                subprocess.check_output(
                    ["sysctl", "-n", "kern.memorystatus_vm_pressure_level"]
                )
            )
            == 1
        ):
            return
        time.sleep(5)
    raise SystemExit("machine pressure")
