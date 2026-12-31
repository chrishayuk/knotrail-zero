"""Paired-opening inference. Verify moves against independent replay and frozen Zero."""

from match import (
    src,
    roots,
    roles,
    options,
    apply,
    start,
    zero,
    ask,
    sha256,
    Path,
    json,
    commit,
)
from collections import Counter
import numpy as np


def score(tier):
    data = json.loads((src / f"tier{tier}.json").read_text())
    assert data["engine"]["commit"] == commit
    assert data["args"][1:] == [
        "-t",
        "1",
        "-hash",
        "18",
        "-nobook",
        "-q",
        "-l",
        str(tier),
    ]
    samples = {r: [] for r in roles}
    schedule = [(i, r, s) for i in range(32) for r in roles for s in range(2)]
    passes = decisions = 0
    for (i, role, seat, line, v), expected in zip(data["games"], schedule, strict=True):
        assert (i, role, seat) == expected and line.startswith(roots[i])
        board = start()
        for ply, m in enumerate(bytes.fromhex(line)):
            c = "BW"[ply % 2]
            if m == 64:
                passes += 1
            elif ply % 2 == seat and 2 * ply >= len(roots[i]):
                assert zero(board, c, i, ply, role) == m
                decisions += 1
            apply(board, c, m)
        assert not any(options(board, c) for c in "BW")
        assert int(ask(["work/cup/audit"], "o " + line)) == v * (-1) ** seat
        samples[role].append(v)
    result = {}
    for role, s in samples.items():
        pairs = (np.array(s).reshape(-1, 2).sum(axis=1) + 2) / 4
        ci = np.random.default_rng(920900).choice(pairs, (20000, 32)).mean(axis=1)
        result[role] = dict(
            wdl=[s.count(v) for v in [1, 0, -1]],
            score=float(pairs.mean()),
            ci=np.quantile(ci, [0.025, 0.975]).tolist(),
        )
    return dict(results=result, passes=passes, native_decisions=decisions)


def pons():
    data = Path("work/crossover/pons.json").read_bytes()
    assert (
        sha256(data).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    rows = json.loads(data)["positions"]
    frozen = json.loads(Path("foundation/cup/results/pons.json").read_text())
    players = dict(
        line.split()
        for line in Path("results/championship2/positions.txt").read_text().splitlines()
    )
    table = {}
    for role in roles:
        actions = players["iii-" + role]
        assert sha256(actions.encode()).hexdigest() == frozen[role]["actions_sha256"]
        counts = Counter()
        for row, m in zip(rows, map(int, actions), strict=True):
            y = [(s > 0) - (s < 0) for s in row["scores"]]
            assert row["scores"][m] != -1000 and max(y) >= 0
            best = max(y)
            case = "unique" if y.count(best) == 1 else "multiple"
            change = {
                (1, 0): "win_draw",
                (1, -1): "win_loss",
                (0, -1): "draw_loss",
            }.get((best, y[m]), "optimal")
            counts[case + "_" + change] += 1
            counts[case] += 1
        assert (
            counts["unique_optimal"] + counts["multiple_optimal"]
            == frozen[role]["right"]
        )
        table[role] = dict(counts)
    return table


if __name__ == "__main__":
    report = dict(egaroucid={str(i): score(i) for i in [1, 3]}, pons=pons())
    text = json.dumps(report, indent=2, sort_keys=True) + "\n"
    f = src / "summary.json"
    if f.exists():
        assert text == f.read_text()
    else:
        f.write_text(text)
    print(report)
