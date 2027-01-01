"""Check crossed controller reconstruction, opening identities, paths and disposition of prior wins."""

from teach import out, g, programs
from authority import apply_worker, decide
from control_metrics import frozen
from verify_control import audit, key, replay, live
from foundation.control.reuse import cross, results
from pathlib import Path
from collections import Counter
import sys
import tempfile
import subprocess


def run(online):
    x = g.load(out / "crossed.gz")
    memo = {}
    for f in x["fits"]:
        step = f["gate"]
        labels = []
        for i, row in enumerate(step["evidence"]):
            v = sum((j - 2) * n for j, n in enumerate(row))
            if v:
                labels.append([i, int(v > 0)])
        if labels:
            assert memo.setdefault(g.digest(labels), (labels, step["learn"])) == (
                labels,
                step["learn"],
            )
    assert cross(lambda labels: memo[g.digest(labels)][1]) == x
    assert g.digest(x) == g.load(out / "cross-pin.json")
    roots = sum(g.load(out / "starts.json") + g.load(out / "extra.json"), [])
    assert (
        len(set(key("o", replay("o", bytes.fromhex(s))) for s in roots))
        == len(roots)
        == 864
    )
    rows = [g.load(out / f"panel{k}.gz") for k in [9, 10]]
    assert [[r for r, _ in p] for p in rows] == g.load(out / "extra.json")
    assert results(rows, x) == g.load(out / "reuse.json")
    n, lines = audit(rows[0] + rows[1])
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        assert list(lines.values()) == list(
            map(
                int,
                subprocess.check_output(
                    [exe], input="".join("o " + s + "\n" for s in lines), text=True
                ).split(),
            )
        )
    h = frozen()["histories"]
    totals = {}
    for label, ids in [("source", range(12)), ("transfer", range(12, 18))]:
        for same in (True, False):
            counts = Counter()
            for f in x["fits"]:
                if (f["first"] == f["suffix"]) != same:
                    continue
                table = [f["gate"]] + h[f["suffix"]]["tables"]["learn_deployment"][1:]
                for root, pairs in rows[0] + rows[1]:
                    for i in ids:
                        for s in pairs[i]:
                            z = s[decide(s, table)][1]
                            counts["games"] += 1
                            counts["prior_wins"] += s[0][1] == 1
                            counts["lost_win"] += s[0][1] == 1 and z < 1
                            counts["new_win"] += s[0][1] < 1 and z == 1
            totals[label + ("_reuse" if same else "_distinct")] = dict(counts)
    g.write(
        out / "reuse-audit.json",
        dict(paths=n, unique=len(lines), roots=len(roots), retention=totals),
    )
    print(n, len(lines), totals, flush=True)
    if not online:
        return
    for labels, r in memo.values():
        assert apply_worker(labels) == r
    old = programs()
    count = 0
    for k, f in enumerate(x["fits"]):
        table = [f["gate"]] + h[f["suffix"]]["tables"]["learn_deployment"][1:]
        for panel in rows:
            root, pairs = panel[k]
            i = k % 18
            for seat, s in enumerate(pairs[i]):
                j = decide(s, table)
                assert live(root, seat, old[i], table, 25) == (*s[j][:2], j)
                count += 1
    g.write(out / "cross-live.json", dict(learn=len(memo), games=count))
    print("new live matches", count)


if __name__ == "__main__":
    run("--offline" not in sys.argv)
