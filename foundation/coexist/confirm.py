"""Check the replication and every prefix of the policy library."""

from audit import verify
from replicate import library, budgets
from players import load, out, write, sign, vote
from route import choose_path, protected_vote
import numpy as np


def assess():
    receipt = load(out / "replica.gz")
    rows = receipt["rows"]
    assert len(rows) == 2048 and receipt["paths"] == list(library())
    verify(rows)
    prior = {
        r["root"]
        for k in ("first", "second", "diagnostic")
        for r in load(out / f"{k}.gz")
    }
    assert len({r["root"] for r in rows} - prior) == len(rows)
    flags = np.array([[v for v, _ in r["proofs"]] for r in rows])
    margins = np.array([r["margins"] for r in rows])
    assert margins.shape == (2048, 8, 32)
    for i in (2, 5, 7):
        # Different programs that behave identically to A in this endgame domain.
        assert np.array_equal(margins[:, 0], margins[:, i])
        assert all(r["proofs"][0] == r["proofs"][i] for r in rows)
    prefix = {}
    for n in budgets:
        scores = np.sign(margins[:, :, :n]).sum(axis=2)
        assert (scores[flags == 1] == n).all()
        old = flags[:, 0]
        levels = []
        for j, name in enumerate(library()):
            pick = np.array([choose_path(s[: j + 1]) for s in scores])
            y = flags[np.arange(len(rows)), pick]
            assert (y >= old).all()
            levels.append(
                dict(
                    path=name,
                    selected=int(sum(pick == j)),
                    wins=int(sum(y)),
                    gains=int(sum(y > old)),
                    losses=int(sum(y < old)),
                    ceiling=int(sum(flags[:, : j + 1].max(axis=1))),
                )
            )
            old = y
        prefix[str(n)] = levels
    fits = load(out / "frozen.json")["models"]
    learning = []
    for h in fits:
        raw = []
        safe = []
        for m in margins:
            u, v = m[:2, :8].tolist()
            x = []
            for ms in (u, v):
                x.extend([sum(map(sign, ms)), min(ms), max(ms), sum(ms), ms.count(0)])
            diff = [b - a for a, b in zip(u, v)]
            x.extend([x[5] - x[0], sum(diff), min(diff), max(diff), 8 - diff.count(0)])
            arm = vote(h["fits"]["path"]["model"], x)
            raw.append(arm)
            safe.append(protected_vote(arm, x[0], 8))

        def stats(sel):
            y = flags[np.arange(len(sel)), sel]
            a = flags[:, 0]
            return dict(
                switches=sum(sel),
                wins=int(sum(y)),
                gains=int(sum(y > a)),
                losses=int(sum(y < a)),
            )

        record = dict(original=stats(raw), veto=stats(safe))
        assert record["veto"]["losses"] == 0
        learning.append(record)
    return dict(prefix=prefix, learned=learning)


if __name__ == "__main__":
    report = assess()
    write(out / "replication.json", report)
    print(report["learned"])
    for n, v in report["prefix"].items():
        print(n, [(r["wins"], r["ceiling"]) for r in v])
