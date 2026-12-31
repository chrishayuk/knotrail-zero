"""Reconstruct the evidence boundary and precomputed trees. Compare fresh live calls without outcome access."""

from teach import g, out, programs
from authority import decide, fit_all, apply_worker
from control_metrics import report, screen, frozen
from foundation.permissions.verify import audit
from world import replay, advance, moves, outcome, key
from matches import direct, choice
from base import candidate
from pathlib import Path
import subprocess
import sys
import tempfile


def live(root, seat, entries, table, cap):
    # The archive is deliberately excluded from this interface.
    p = tuple(bytes.fromhex(root))
    b = replay("o", p)
    used = 0
    allowed = True
    while legal := moves("o", b):
        if len(legal) == 1:
            m = legal[0]
        elif (
            len(p) % 2 != seat
            or not allowed
            or used >= cap
            or not (16 <= b.count(".") <= 40)
        ):
            m = direct("o", b, p, 0)
        else:
            (m, alt), x = choice(b, p)
            if candidate({"entries": entries}, x):
                z = int(
                    "".join(
                        "1" if v else "0"
                        for v in (
                            x[2] <= 250000,
                            x[1],
                            x[0] <= 100000,
                            b.count(".") <= 28,
                        )
                    ),
                    2,
                )
                allowed = used < len(table) and table[used]["decision"][z] > 0
                if allowed:
                    used += 1
                    m = alt
        b = advance("o", b, m)
        p += (m,)
    return bytes(p).hex(), outcome("o", b) * (-1) ** (len(p) + seat), used


def records(models):
    memo = {}
    for h in models["histories"]:
        for t in ("isolated", "deployment"):
            for step in h["tables"]["learn_" + t]:
                receipt = step["learn"]
                if not receipt:
                    continue
                obs = []
                for i, hist in enumerate(step["evidence"]):
                    v = sum((j - 2) * n for j, n in enumerate(hist))
                    if v:
                        obs.append([i, int(v > 0)])
                k = g.digest(obs)
                assert memo.setdefault(k, (obs, receipt)) == (obs, receipt)
                assert receipt["selected"]
                assert step["decision"] == [
                    {13: 1, 16: -1, None: 0}[v] for v in receipt["values"]
                ]
    assert models == fit_all(lambda labels: memo[g.digest(labels)][1])
    return memo


def verify(online):
    models = frozen()
    panels = [g.load(out / f"panel{i}.gz") for i in range(9)]
    assert [len(p) for p in panels] == [48] * 6 + [64, 128, 128]
    assert g.load(out / "starts.json") == [[r[0] for r in p] for p in panels]
    policy = programs()
    assert g.digest(policy) == models["sources"]["programs"]
    memo = records(models)
    ledger = {}
    total = 0
    seen = set()
    for p in panels:
        n, lines = audit(p)
        total += n
        assert not ledger.keys() & lines.keys()
        ledger.update(lines)
        for root, _ in p:
            k = key("o", replay("o", bytes.fromhex(root)))
            assert k not in seen
            seen.add(k)
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        assert list(ledger.values()) == list(
            map(
                int,
                subprocess.check_output(
                    [exe], input="".join("o " + s + "\n" for s in ledger), text=True
                ).split(),
            )
        )
    assert g.load(out / "private.json") == screen(panels[6], models)
    assert g.load(out / "exam.json") == report(*panels[7:], models)
    check = dict(
        roots=len(seen),
        references=total,
        unique=len(ledger),
        distinct_lessons=len(memo),
    )
    print(check, flush=True)
    g.write(out / "audit.json", check)
    if not online:
        return
    trials = 0
    for panel in panels[7:]:
        for i, entries in enumerate(policy):
            root, pairs = panel[i]
            h = models["histories"][i % 6]
            for t in ("isolated", "deployment"):
                table = h["tables"]["learn_" + t]
                for cap in (1, 25):
                    for seat, s in enumerate(pairs[i]):
                        j = decide(s, table, cap)
                        assert live(root, seat, entries, table, cap) == (*s[j][:2], j)
                        trials += 1
    print("live games", trials, flush=True)
    for k, (obs, receipt) in sorted(memo.items()):
        assert receipt == apply_worker(obs), k
    g.write(out / "live.json", dict(games=trials, rebuilt=len(memo)))
    print("identical Learn rebuilds", len(memo))


if __name__ == "__main__":
    verify("--offline" not in sys.argv)
