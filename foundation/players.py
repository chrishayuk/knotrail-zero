"""Verify the two independent release candidates. Run from the checkout root."""

from pathlib import Path
import hashlib
import json
import random
import statistics
import subprocess
import sys
import resource

sys.path.insert(0, "search-study/othello-replay")
from panel import start, apply, options

out = Path("work/players")
out.mkdir(parents=True, exist_ok=True)
web = Path("work/snapshot/othello-web")
old, old_o = map(Path, sys.argv[1:])
new = Path("championship2/target/release/zero-iii")
roles = ["direct", "guided", "champion"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def asset(path):
    return dict(bytes=path.stat().st_size, sha256=sha(path.read_bytes()))


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


def opening(rng, n):
    while True:
        b, path = start(), []
        for i in range(n):
            turn = "BW"[i % 2]
            moves = options(b, turn)
            if not moves:
                break
            m = rng.choice(moves)
            path.append(m)
            apply(b, turn, m)
        else:
            return b, path


def connect():
    openings = Path("results/championship2/openings.txt").read_bytes()
    models = list(
        map(
            Path,
            [
                "results/championship2/" + name
                for name in ["compact.bin", "filter.rules", "zero-iii.wasm"]
            ]
            + ["results/championship/" + name + ".model" for name in roles[1:]],
        )
    )
    data = dict(openings=sha(openings), assets={m.name: asset(m) for m in models})
    for role in roles:
        times, actions = [[], []], []
        for i in range(5):
            for j in [i % 2, 1 - i % 2]:
                rows = subprocess.check_output(
                    [[old, new][j], role, "100"], input=openings
                )
                fields = [s.split() for s in rows.splitlines()]
                times[j].append(sum(float(r[1]) for r in fields) / len(fields))
                actions.append(bytes(int(r[0]) for r in fields))
        assert len(set(actions)) == 1 and len(actions[0]) == 512
        data[role] = dict(actions=sha(actions[0]), sims=0 if role == "direct" else 100)
        metrics[role] = dict(c4_cpu_us_old_new=[statistics.median(t) for t in times])
    return data


def game(proc, log, b, moves, side, op, seed):
    while True:
        ply = len(moves)
        a, d = "BW"[ply % 2], "WB"[ply % 2]
        if not options(b, a):
            if not options(b, d):
                break
            m = 64
        else:
            mine, theirs = [
                sum(1 << i for i, x in enumerate(b) if x == t) for t in [a, d]
            ]
            who = op if ply % 2 == side else 7
            query = f"{mine} {theirs} {who} {seed} {ply} 100 0 0"
            proc.stdin.write(query + "\n")
            proc.stdin.flush()
            reply = json.loads(proc.stdout.readline())
            m = reply["move"]
            log.append((query, m, reply["simulations"]))
        apply(b, a, m)
        moves.append(m)
    margin = b.count("BW"[side]) - b.count("WB"[side])
    return (margin > 0) - (margin < 0)


def othello():
    rng = random.Random(918440)
    openings = [opening(rng, 8 + 8 * (i % 2)) for i in range(64)]
    assert len({tuple(b) for b, _ in openings}) == 64
    assets = sorted((web / "v1/models").glob("*.json")) + [web / "v1/othello.wasm"]
    data = dict(assets={p.name: asset(p) for p in assets}, seed=918440)
    engine = web / "local/native"
    fixtures = {}
    for op, role in enumerate(roles, 3):
        games, scores, log = [], [], []
        begin = cpu()
        with subprocess.Popen(
            [engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
        ) as proc:
            for i, (b, path) in enumerate(openings):
                for side in [0, 1]:
                    moves = path[:]
                    scores.append(game(proc, log, b[:], moves, side, op, 918440 + i))
                    games.append(bytes(moves).hex())
            proc.stdin.close()
            assert proc.wait() == 0
        metrics[role]["o_match_cpu_s"] = round(cpu() - begin, 4)
        metrics[role]["o_replay_cpu_s"] = []
        batch = "".join(q + "\n" for q, _, _ in log)
        for binary in (old_o, engine):
            begin = cpu()
            raw = subprocess.check_output([binary], input=batch, text=True)
            metrics[role]["o_replay_cpu_s"].append(round(cpu() - begin, 4))
            for (_, m, sims), row in zip(log, raw.splitlines(), strict=True):
                r = json.loads(row)
                assert (r["move"], r["simulations"]) == (m, sims)
        subprocess.run(
            ["node", "foundation/parity.mjs", assets[-1]],
            input=json.dumps(log),
            text=True,
            check=True,
        )
        pairs = [(a + b + 2) / 4 for a, b in zip(scores[::2], scores[1::2])]
        mean = statistics.mean(pairs)
        half = 1.99834 * statistics.stdev(pairs) / 8
        fixtures[role] = dict(games=games, results=scores)
        data[role] = dict(
            decisions=len(log),
            matched=sha(json.dumps(log).encode()),
            score=mean,
            ci95=[mean - half, mean + half],
            wdl=[scores.count(x) for x in (1, 0, -1)],
            op=op,
            sims=0 if op == 3 else 100,
            fit=int(op == 3),
        )
        print(role, data[role], flush=True)
    packet = json.dumps(fixtures, sort_keys=True).encode()
    data["games"] = sha(packet)
    (out / "games.json").write_bytes(packet)
    return data


metrics = dict(
    c4_native_bytes=[p.stat().st_size for p in [old, new]],
    o_native_bytes=[p.stat().st_size for p in [old_o, web / "local/native"]],
)
for label, record in [
    ("baseline", dict(connect=connect(), othello=othello())),
    ("cost", metrics),
]:
    (out / (label + ".json")).write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n"
    )
    expected = Path("foundation/results") / (label + ".json")
    if label == "baseline" and expected.exists():
        assert record == json.loads(expected.read_text())
