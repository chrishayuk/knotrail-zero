"""Recheck Rust proofs and reconstruct every summary from frozen decisions."""

import subprocess
import numpy as np
from exam import branches, seen_training
from players import (
    load,
    out,
    scratch,
    write,
    parents,
    roots,
    cases,
    draw,
    Random,
    sha256,
)


def verify(rows):
    lines = []
    expected = []
    for r in rows:
        for flag, actions in r["proofs"]:
            lines.append(r["root"] + " " + actions + "\n")
            expected.append(flag)
    got = subprocess.check_output([scratch / "verify"], input="".join(lines), text=True)
    assert list(map(int, got.split())) == expected


def report(rows, fits):
    predictions = {}
    for r in rows:
        flags = [v for v, _ in r["proofs"]]
        for name, arms in branches(fits, r["local"], r["x"]).items():
            predictions.setdefault(name, []).append([flags[k] for k in arms])
        predictions.setdefault("context", []).append(flags[2:])
    if len(rows) == 3:
        assert predictions["A"] == [[0] * 3, [1] * 3, [1] * 3]
        assert predictions["B"] == [[1] * 3, [0] * 3, [0] * 3]
        return {k: np.array(v).T.tolist() for k, v in predictions.items()}
    a = np.array(predictions["A"])
    b = np.array(predictions["B"])
    summary = {}
    for name, values in predictions.items():
        y = np.array(values)
        assert y.shape == (2048, 3)
        gain = (y > a).sum(axis=0)
        loss = (y < a).sum(axis=0)
        # One draw per board, preserve pairings and shared positions across fits.
        net = (y - a).sum(axis=1)
        levels, freq = np.unique(net, return_counts=True)
        counts = np.random.default_rng(919500).multinomial(
            len(rows), freq / len(rows), 20000
        )
        ci = np.quantile(counts @ levels / 3, [0.025, 0.975])
        eligible = bool(ci[0] > 0 and (loss * 100 <= a.sum(axis=0)).all())
        summary[name] = dict(
            wins=y.sum(axis=0).tolist(),
            gains=gain.tolist(),
            losses=loss.tolist(),
            net=(gain - loss).tolist(),
            b_only=((y > a) & (b > a)).sum(axis=0).tolist(),
            novel=(y > np.maximum(a, b)).sum(axis=0).tolist(),
            ci=ci.round(3).tolist(),
            avg=round(float(net.sum() / 3), 3),
            passes=eligible,
        )
    return summary


if __name__ == "__main__":
    scratch.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "--cfg",
            "disc",
            "foundation/two/verify.rs",
            "-o",
            scratch / "verify",
        ],
        check=True,
    )
    frozen = load(out / "frozen.json")
    assert frozen["parents"] == parents
    for h, r in enumerate(frozen["models"]):
        assert sha256((out / f"teach{h}.gz").read_bytes()).hexdigest() == r["sha"]
    seen = seen_training()
    reports = {}
    for i, name in enumerate(["first", "second", "diagnostic"]):
        rows = load(out / f"{name}.gz")
        rng = Random(919200 + i)
        assert len(rows) == (3 if i == 2 else 2048)
        for j, r in enumerate(rows):
            p = roots[cases[j]] if i == 2 else draw(rng, seen)[0]
            assert r["root"] == bytes(p).hex()
        verify(rows)
        reports[name] = report(rows, frozen["models"])
        print(name, len(rows) * 5, "proofs verified", flush=True)
    write(out / "report.json", reports)
