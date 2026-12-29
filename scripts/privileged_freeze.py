"""Commit to scratch-only fits before running the external examination."""

from pathlib import Path
from privileged_data import lab, root, seeds, base, save, digest


def templates(p):
    return [t.split()[2:] for t in p.read_text().splitlines()[1:]]


def freeze():
    files = [base, lab / "fit.txt", lab / "holdout.txt", root / "openings.txt"]
    rows = ["policy,observations,iterations,objective,gradient_norm,convex_gap_bound\n"]
    names = [
        f"{arm}-{width}-pool"
        for width in [576, 480]
        for arm in ["visits", "search", "exact", "mass"]
    ]
    names.extend(f"exact-576-{s}" for s in seeds)
    for name in names:
        _, width, seed = name.split("-")
        p = lab / (name + ".diagnostic")
        ref = (
            base
            if width == "480"
            else Path(
                f"results/structure/structural-{seeds[0] if seed == 'pool' else seed}.model"
            )
        )
        assert templates(p) == templates(ref)
        files.append(p)
        rows.append((lab / (name + ".csv")).read_text())
    save(root / "optimisation.csv", "".join(rows))
    save(root / "diagnostics.sha256", "".join(f"{digest(p)}  {p}\n" for p in files))


if __name__ == "__main__":
    freeze()
