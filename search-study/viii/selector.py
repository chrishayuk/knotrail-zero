"""Cross-fit on historical private loss only, before opening the fresh evaluation."""

from forks import read, put, dest, prev, source, sha
import numpy as np


def arms(h):
    trained = source(h)["hist"][-1]["terms"]
    branches = read(dest / f"fork-{h}.gz")
    models = {"on": trained}
    for g in branches["parents"]:
        assert trained[g][-1] == 0
        models[f"cut{g}"] = branches["branches"][str(g)][-1][1]["terms"]
        models[f"release{g}"] = [
            t[:3] + [-1, 0, t[5]] if t[0] < 4000 and t[3] == g else t for t in trained
        ]
        models[f"mute{g}"] = [
            t[:5] + [0] if t[0] < 4000 and t[3] == g else t for t in trained
        ]
    for m in ("temporary", "flat"):
        f = prev / f"r-{h}-{m}.gz"
        assert read(prev / "r-lock.json")[f.name] == sha(f.read_bytes())
        models[m] = read(f)["hist"][-1]["terms"]
    for j, row in enumerate(read(dest / f"develop-{h}.gz"), 1):
        for name, d in row["fits"].items():
            models[name + str(j)] = d["after"]["terms"]
    return models


def rows():
    cells = []
    for h in range(12):
        baseline = source(h)["hist"][-1]
        order = read(prev / f"order{h}.json")
        desc = read(prev / f"descriptor{h}.json")
        tree = read(dest / f"fork-{h}.gz")
        for g in tree["parents"]:
            cut = tree["branches"][str(g)][-1][1]
            children = [t for t in baseline["terms"] if t[0] < 4000 and t[3] == g]
            assert len(children) > 0
            cells.append(
                dict(
                    history=h,
                    parent=g,
                    anchor=g == tree["parents"][0],
                    children=children,
                    x=desc["x"][order["pool"].index(g)],
                    delta=(cut["loss"] - baseline["loss"]) / 1e12,
                )
            )
    return cells


def fit():
    cases = rows()
    for j in (0, 1):
        training = [r for r in cases if r["history"] // 6 != j]
        x = np.asarray([r["x"] for r in training])
        y = np.asarray([r["delta"] for r in training])
        scale = np.maximum(x.std(0), 1e-9)
        z = (x - x.mean(0)) / scale
        beta = np.linalg.solve(z.T @ z + 32 * np.eye(7), z.T @ (y - y.mean()))
        for r in cases:
            if r["history"] // 6 == j:
                r["estimate"] = round(
                    float((r["x"] - x.mean(0)) / scale @ beta + y.mean()), 13
                )
    put(dest / "selection.json", cases)
    paths = [
        dest / f"{name}-{h}.gz" for h in range(12) for name in ("fork", "develop")
    ] + [dest / "selection.json"]
    for h in range(12):
        arms(h)
    put(dest / "lock.json", {f.name: sha(f.read_bytes()) for f in paths})


if __name__ == "__main__":
    fit()
