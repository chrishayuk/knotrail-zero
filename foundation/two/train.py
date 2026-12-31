"""Reproduce Foundation 1 before stricter prospective learning. No exam inputs."""

import sys, tempfile, subprocess, json
from pathlib import Path

sys.path.insert(0, "foundation")
import cycle
from world import names, lab, write, load

cycle.exe = lab / "consumer/target/release/zero-f2"


def migration():
    frozen = load(Path("foundation/results/cycle.json"))
    for g in names:
        with tempfile.TemporaryDirectory(dir=lab) as root:
            report, _ = cycle.test(g, Path(root))
            assert report == frozen[g], g
            print(g, "full acquisition & restoration parity", flush=True)


def fit(g, j, strict):
    name = f"{g}{j}" + ("" if strict else "-net")
    d = lab / name
    training = load(lab / f"{g}{j}.gz")
    rows = training["qualification"]["rows"]

    def one(folder):
        folder.mkdir()
        db = folder / "state"
        pin = cycle.run(db, "begin", data=training)
        steps = []
        models = [cycle.run(db, "export", g)]
        for i in range(10):
            result = subprocess.run(
                [cycle.exe, "protect" if strict else "step", db],
                text=True,
                capture_output=True,
            )
            if result.returncode:
                if "no improving untried predicate" in result.stderr:
                    break
                raise RuntimeError(result.stderr)
            r = json.loads(result.stdout)
            assert r["base"] == pin
            pin = r["revision"]
            model = cycle.run(db, "export", g)
            before = cycle.evaluate(models[-1], rows)[1]
            after = cycle.evaluate(model, rows)[1]
            q = r["qualification"]
            if r["accepted"]:
                assert q["net"] > 0
                if strict:
                    assert q["gross_loss"] == 0 and all(
                        b >= a for a, b in zip(before, after)
                    )
                assert sum(after) - sum(before) == q["net"]
            else:
                assert before == after
            steps.append(r)
            models.append(model)
        return dict(steps=steps, models=models)

    # Regenerate in an isolated directory. Never train into an assessed graph.
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        root = Path(tmp) / "graph"
        trial = one(root)
        if not d.exists():
            root.rename(d)
    assert cycle.run(d / "state", "export", g) == trial["models"][-1]
    write(lab / f"{name}.json", trial)
    print(
        name,
        len(trial["steps"]),
        "trials",
        sum(r["accepted"] for r in trial["steps"]),
        "accepted",
        flush=True,
    )


if __name__ == "__main__":
    migration()
    for g in names:
        for j in range(3):
            fit(g, j, True)
            fit(g, j, False)
