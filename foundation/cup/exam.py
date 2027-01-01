"""Play no training games. Query frozen policies before comparing optimal actions."""

from pathlib import Path
import csv, hashlib, json, random, subprocess
from events import ask, roles
from o import start, apply, options, canonical, replay, native
from c import choose
from external import cases, measure

lab = Path("work/cup")


def connect():
    rows = cases()
    assert len(rows) == 6705
    ref = dict(
        line.split()
        for line in Path("results/championship2/positions.txt").read_text().splitlines()
    )
    expected = [
        ref[k]
        for k in (
            "iii-direct",
            "iii-guided",
            "iii-champion",
            "pooled-3",
            "joint-mirror",
            "mirror-ema",
        )
    ]
    expected.append(Path("results/championship2/arena-actions.txt").read_text().strip())
    lines = "".join(r["moves"] + "\n" for r in rows)
    scores = {}
    for role, want in zip(
        [*roles, *["old-" + r for r in roles], "arena"], expected, strict=True
    ):
        n = 0 if role.endswith("direct") or role == "arena" else 100
        actual = [choose(role, r["moves"], 1, n, 0)[0] for r in rows]
        if role in roles:
            baseline = subprocess.check_output(
                ["championship2/target/release/zero-iii", role, "100"],
                text=True,
                input=lines,
            )
            assert actual == [int(line.split()[0]) for line in baseline.splitlines()]
        actions = "".join(map(str, actual))
        scores[role] = dict(
            right=measure(actual, rows),
            cases=len(rows),
            same_decisions=sum(a == b for a, b in zip(actions, want, strict=True)),
            actions_sha256=hashlib.sha256(actions.encode()).hexdigest(),
        )
        print(role, scores[role], flush=True)
        if role in roles or role == "arena":
            assert actions == want
    (lab / "pons.json").write_text(json.dumps(scores, indent=2) + "\n")


def endgames():
    seen = set()
    with open("search-study/twin/results/ot-exam.csv") as f:
        for row in csv.DictReader(f):
            seen.add(canonical(replay(bytes.fromhex(row["path"]))))
    rng = random.Random(4631003)
    j = 0
    while j < 1024:
        b = start()
        path = []
        while b.count(".") > 6:
            c = "BW"[len(path) % 2]
            legal = options(b, c)
            if not legal and not options(b, "WB"[len(path) % 2]):
                break
            path.append(rng.choice(legal) if legal else 64)
            apply(b, c, path[-1])
        if b.count(".") != 6 or len(options(b, "BW"[len(path) % 2])) < 2:
            continue
        key = canonical(b)
        if key in seen:
            continue
        seen.add(key)
        moves = [native(b, len(path), r, j, 100, 0, True)[0] for r in roles]
        yield bytes(path).hex(), moves
        j += 1


def othello():
    rows = list(endgames())
    scored = []
    for line, moves in rows:
        it = iter(map(int, ask(["work/cup/audit"], "solve " + line).split()))
        exact = dict(zip(it, it, strict=True))
        assert all(m in exact for m in moves)
        scored.append([line, moves, exact])
    (lab / "endgames.jsonl").write_text(
        "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in scored)
    )
    print(
        "Othello",
        [sum(q[m[i]] == max(q.values()) for _, m, q in scored) for i in range(3)],
    )


if __name__ == "__main__":
    connect()
    othello()
