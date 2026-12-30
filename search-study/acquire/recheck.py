"""Add veto observations on the same sealed trajectories. No new teaching."""

from facts import out, store, sha, fit, observation, raw, evidence, gzip
import numpy as np


def extended(k):
    base = np.frombuffer(evidence(k), "<u8").reshape(3, 4096).T.tolist()
    paths = [
        bytes.fromhex(row.split()[0])
        for i, row in enumerate(gzip.open(out / f"lessons-{k}.gz", "rt"))
        if i % 3 != 2
    ]
    for t in range(22, 51, 4):
        base.extend(observation(p, t) for p in paths)
    assert len(base) == 9 * 4096
    return raw(base)


if __name__ == "__main__":
    for k in range(3):
        if not (out / f"review-{k}-chain.txt").exists():
            fit(k, 2, extended(k), "review")
    store("review.json", {p.name: sha(p) for p in out.glob("review-*")})
