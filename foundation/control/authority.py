"""Zero supplies the payoff contrasts and a two-tree encoding. Learn alone searches projections."""

from teach import lab, out, g
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import os

exe = Path(
    os.environ.get(
        "LEARN_CONTEXT",
        "../../../knotrail-learn-qualification/LEARN-CONTEXT-001/bin/learn-context",
    )
)
sha = "ecea47913cac3cf29e1b9d63c87043968e723af03d3ffa9265aa3a21fd30bd73"
bindings = [[{}, [2, "a", 7], 9], [{}, [2, "b", 7], 14]]
expr = [2, "a", 3, "b", 4]
probe = [3, "a", 5, "b", 2]
keys = "pqrs"
cells = range(16)
targets = ("isolated", "deployment")
methods = ("learn", "pooled", "cell")


def attrs(i):
    return {k: str((i >> j) & 1) for j, k in enumerate(keys)}


def context(fork):
    _, _, _, n, gap, vote, distance, _, _ = fork
    return (n <= 28) + 2 * (gap <= 100000) + 4 * vote + 8 * (distance <= 250000)


def request(db, op, **kw):
    result = json.loads(
        subprocess.check_output(
            [exe, db], input=json.dumps(dict(op=op, **kw)) + "\n", text=True, timeout=45
        )
    )
    assert result["ok"], result.get("error")
    return result


def apply_worker(labels):
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == sha
    assert labels
    observations = bindings + [
        [attrs(i), expr, 14 if grant else 20] for i, grant in labels
    ]
    with tempfile.TemporaryDirectory(dir=lab) as d:
        db = Path(d) / "core"
        m = request(db, "fit", observations=observations, search="exhaustive")
        assert m["protocol"] == "LEARN-CONTEXT-001/1"
        assert m == request(db, "read", pin=m["pin"])
        rows = request(
            db, "predict", pin=m["pin"], queries=[[attrs(i), probe] for i in cells]
        )["rows"]
        assert len(rows) == 16 and all(r["value"] in (13, 16, None) for r in rows)
        return dict(
            pin=m["pin"],
            state=m["state"],
            selected=m["selected"],
            record=g.digest(m),
            status=[r["status"] for r in rows],
            values=[r["value"] for r in rows],
            receipts=g.digest(rows),
        )


def learn(goals, method, worker):
    # No use count is learned on the examination. Unseen depths have no permission.
    def sign(x):
        return int(x > 0) - int(x < 0)

    totals = [sum(row) for row in goals]
    labels = [[i, int(z > 0)] for i, z in enumerate(totals) if z]
    if method == "pooled":
        chosen = [sign(sum(totals))] * 16
    elif method == "cell" or not labels:
        chosen = list(map(sign, totals))
    else:
        rec = worker(labels)
        assert rec["selected"]
        chosen = [{13: 1, 16: -1, None: 0}[v] for v in rec["values"]]
        for i, label in labels:
            assert chosen[i] == 2 * label - 1
    return dict(
        evidence=[[row.count(z) for z in range(-2, 3)] for row in goals],
        decision=chosen,
        learn=rec if method == "learn" and labels else None,
    )


def decide(seq, table, cap=25):
    for t, z in enumerate(seq[:-1]):
        if t >= cap or t >= len(table) or table[t]["decision"][context(z)] != 1:
            return t
    return len(seq) - 1


def fit(seqs, target, method, worker):
    steps = [None] * max(len(s) - 1 for s in seqs)
    for t in reversed(range(len(steps))):
        goals = [[] for _ in cells]
        for s in seqs:
            if t >= len(s) - 1:
                continue
            later = 0 if target == "isolated" else decide(s[t + 1 :], steps[t + 1 :])
            goals[context(s[t])].append(s[t + 1 + later][1] - s[t][1])
        steps[t] = learn(goals, method, worker)
    return steps


def fit_all(worker):
    fitted = []
    for h in range(6):
        rows = g.load(out / f"panel{h}.gz")
        seqs = [s for _, pairs in rows for pair in pairs for s in pair]
        tables = {
            m + "_" + t: fit(seqs, t, m, worker) for t in targets for m in methods
        }
        fitted.append(dict(history=h, observations=g.digest(rows), tables=tables))
    return dict(worker=sha, sources=g.load(out / "pin.json"), histories=fitted)
