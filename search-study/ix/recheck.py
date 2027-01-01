"""Regenerate paths, teaching, graph steps and private trials for a fixed learner."""

from collections import Counter
from curriculum import read, out, source, home, lesson, prepare, identity
from choose import fit
import numpy as np


def recheck(h, m):
    params = None
    if m == "learned":
        params = read(out / "rules.json")[h // 6]
        other = fit(h // 6)
        assert h not in params["train"] and params["train"] == other["train"]
        for key in ("coef", "offset"):
            np.testing.assert_allclose(params[key], other[key], atol=1e-12)
    tip = source(h)["hist"][-1]
    checks = (home / f"{36 + h}-check.txt").read_bytes().splitlines()
    counts = Counter()
    for j, r in enumerate(read(out / f"{m}-{h}.gz")):
        regenerated = prepare(h, j, m, tip["terms"], tip["pin"], counts, params)
        assert identity(regenerated) == identity({k: r[k] for k in regenerated})
        v, _ = lesson(h, j, tip["terms"], regenerated["records"], checks[j::10][:72])
        assert r["fit"] == v
        tip = v["after"]
    print(h, m, tip["pin"], flush=True)


if __name__ == "__main__":
    for h in (0, 11):
        recheck(h, "learned")
    recheck(1, "uniform")
    recheck(1, "replay")
