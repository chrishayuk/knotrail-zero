"""Public-only decision fixture verification for both games, including forced passes."""

from pathlib import Path
import json, hashlib, subprocess, sys, resource

sys.path.insert(0, "search-study/othello-replay")
from panel import start, options, apply

results = Path("foundation/results")
frozen = json.loads((results / "baseline.json").read_text())
cases = (results / "games.json").read_bytes()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


assert sha(cases) == frozen["othello"]["games"]
openings = Path("results/championship2/openings.txt").read_bytes()
assert sha(openings) == frozen["connect"]["openings"]
for name, record in frozen["connect"]["assets"].items():
    d = "championship" if name.endswith(".model") else "championship2"
    assert sha((Path("results") / d / name).read_bytes()) == record["sha256"]

for role, data in json.loads(cases).items():
    c = frozen["connect"][role]
    native = subprocess.check_output(
        ["championship2/target/release/zero-iii", role, "100"], input=openings
    )
    assert sha(bytes(int(l.split()[0]) for l in native.splitlines())) == c["actions"]
    profile = frozen["othello"][role]
    queries, expected, log = [], [], []
    for j, (record, score) in enumerate(
        zip(data["games"], data["results"], strict=True)
    ):
        b = start()
        i, side = divmod(j, 2)
        seed = 918440 + i
        moves = bytes.fromhex(record)
        for ply in range(len(moves) + 1):
            a, d = "BW"[ply % 2], "WB"[ply % 2]
            mine, theirs = [
                sum(1 << k for k, t in enumerate(b) if t == who) for who in [a, d]
            ]
            m = moves[ply] if ply < len(moves) else 65
            if ply >= 8 + 8 * (i % 2):
                current = role if ply % 2 == side else "uct"
                op = profile["op"] if current == role else 7
                queries.append(f"{mine} {theirs} {current} {seed} {ply} 100\n")
                n = 0 if m >= 64 or current == "direct" else 100
                expected.append((m, n))
                if m < 64:
                    log.append((f"{mine} {theirs} {op} {seed} {ply} 100 0 0", m, n))
            if m == 65:
                assert not options(b, a) and not options(b, d)
            else:
                apply(b, a, m)
        margin = b.count("BW"[side]) - b.count("WB"[side])
        assert (margin > 0) - (margin < 0) == score
    assert sha(json.dumps(log).encode()) == profile["matched"]
    before = cpu()
    raw = subprocess.check_output(
        ["work/othello/zero-othello"], input="".join(queries), text=True
    )
    for row, q, reference in zip(raw.splitlines(), queries, expected, strict=True):
        assert tuple(map(int, row.split())) == reference, (q, row, reference)
    print(
        role,
        "512 Connect Four decisions,",
        len(log),
        "Othello decisions,",
        expected.count((64, 0)),
        "passes, 128 terminals,",
        round(cpu() - before, 4),
        "Othello CPU s",
    )
