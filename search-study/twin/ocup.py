"""Frozen whole-game and independent endgame Othello examinations."""

from shared import write, lab, out, table
from record import value
from rounds import options, state, apply, exclude, searches
from compare import sym
from games import initial, replay
from streams import generate
from fetch import raw
from judge import payload, model
from queries import pairs, Address, from_batch
from rivals import Edax, neural
import random
import subprocess
import gzip
import resource
import sys
import numpy as np

names = ["Direct", "Guided", "Value", "Champion", "Consolidated"]


def cpu():
    total = 0.0
    for arg in [resource.RUSAGE_SELF, resource.RUSAGE_CHILDREN]:
        x = resource.getrusage(arg)
        total += x.ru_utime + x.ru_stime
    return total * 1e6


def policy(boards, k):
    t = cpu()
    b = Address(k, boards)
    q = from_batch(b)
    cfg = model("mixed", k)
    vote = payload(q, cfg, 0) > cfg["packs"][0]["cut"]
    moves = b.moves[pairs(b)[np.arange(len(boards)), vote.astype(int)]]
    return moves, (cpu() - t) / len(boards)


def vote(boards, allfits=True):
    moves, us = policy(boards, 0)
    if not allfits:
        return moves, None, us, 0.0
    votes = [moves]
    cost = us
    for k in (1, 2):
        m, t = policy(boards, k)
        votes.append(m)
        cost += t
    avg = [int(np.bincount(row).argmax()) for row in zip(*votes)]
    return moves, avg, us, cost


def engine(req):
    if not req:
        return []
    data = "".join(" ".join(map(str, r)) + "\n" for r in req)
    s = subprocess.check_output([lab / "ot"], input=data, text=True)
    return [
        (int(m), int(n), float(c)) for m, n, c in [r.split() for r in s.splitlines()]
    ]


def roots():
    if (out / "ot-starts.txt").exists():
        return (out / "ot-starts.txt").read_text().splitlines()
    seen = exclude()
    for p in [
        value.out / "starts.txt",
        value.previous.out / "starts.txt",
        value.archive.out / "starts.txt",
        value.archive.here / "excluded.txt",
        *(value.archive.prior.out / f"{a}.txt" for a in ["openings", "repeat"]),
    ]:
        for r in p.read_text().splitlines():
            seen.add(sym(*state(replay(8, bytes.fromhex(r))[0], 1)))
    starts = []
    for f in [0, 1]:
        rng = random.Random(689500 + f)
        batch = [(initial(8), []) for _ in range(100)]
        for t in range(16 + 8 * f):
            side = (-1) ** t
            batch = [(b, r) for b, r in batch if options(b, side)]
            req = [
                (*state(b, side), 689601 + i, t, 30) for i, (b, r) in enumerate(batch)
            ]
            answer = searches(req) if f and t >= 6 else {}
            for (b, r), key in zip(batch, req):
                m = answer.get(key, rng.choice(options(b, side)))
                apply(b, side, m)
                r.append(m)
        rows = []
        for b, r in batch:
            key = sym(*state(b, 1))
            if key not in seen and options(b, 1):
                seen.add(key)
                rows.append(bytes(r).hex())
        assert len(rows) >= 48
        starts.append(rows[:48])
    write("ot-starts.txt", "".join(x + "\n" for pair in zip(*starts) for x in pair))
    return roots()


def run(kind, plan, dest=None):
    dest = dest or f"ot-{kind}.gz"
    if (out / dest).exists():
        return
    starts = roots()
    active = {}
    for arm, opp, count in plan:
        for i in range(count):
            r = bytes.fromhex(starts[i]) if kind != "standard" else b""
            for seat in [0, 1]:
                active[arm, opp, i, seat] = [replay(8, r)[0], r, [], [0.0, 0.0], [0, 0]]
    engines = {
        o: Edax(int(o[-1])) for o in {x[1] for x in plan} if o.startswith("edax")
    }
    games = []
    for t in range(96):
        if not active:
            break
        side = (-1) ** t
        live = {}
        for key, (b, path, log, used, num) in active.items():
            arm, opp, i, seat = key
            ops = options(b, side)
            if not ops and not options(b, -side):
                score = 1 + int(np.sign(sum(b.values()) * (-1) ** seat))
                games.append(" ".join(map(str, [*key, score, path.hex(), *log])) + "\n")
            else:
                live[key] = (state(b, side), ops, (t + seat) % 2)
        boards = list(
            dict.fromkeys(
                pos
                for (a, *_), (pos, ops, rival) in live.items()
                if ops and not rival and a != 2
            )
        )
        prior = {}
        if boards:
            allfits = any(key[0] == 4 for key in live)
            preds, avg, us, cost = vote(boards, allfits)
            prior = {
                p: (preds[j], avg[j] if allfits else None) for j, p in enumerate(boards)
            }
        req = {}
        net = {}
        actions = {}
        for key, (pos, ops, rival) in live.items():
            arm, opp, i, seat = key
            b, path, _, used, num = active[key]
            if not ops:
                actions[key] = (64, 0, 0.0)
                continue
            if rival and opp == "random":
                actions[key] = (random.Random(f"tw/{i}/{seat}/{t}").choice(ops), 0, 0.0)
            elif rival and opp == "net":
                net[key] = (b, side, ops)
            elif rival and opp in engines:
                actions[key] = (engines[opp].choose(path), 0, 0.0)
            elif not rival and arm in (0, 4):
                actions[key] = (prior[pos][arm == 4], 0, us if arm == 0 else cost)
            else:
                count = int(opp) if rival and opp.isdigit() else 100
                p = (
                    65
                    if rival and opp == "ab"
                    else int(prior[pos][0])
                    if not rival and arm in (1, 3)
                    else 64
                )
                charge = us if p < 64 else 0.0
                budget = (
                    max(1, int(5000 * (1 + num[rival]) - used[rival] - charge))
                    if kind == "clock"
                    else 0
                )
                req[key] = (
                    *pos,
                    700000 + 2 * i + seat,
                    t,
                    count,
                    budget,
                    p,
                    int(not rival and arm in (2, 3)),
                )
        if net:
            for key, a in zip(net, neural(list(net.values())), strict=True):
                actions[key] = (a, 0, 0.0)
        unique = list(dict.fromkeys(req.values()))
        z = dict(zip(unique, engine(unique), strict=True))
        for key, r in req.items():
            a, n, c = z[r]
            actions[key] = (a, n, c + (us if r[-2] < 64 else 0.0))
        active = {k: active[k] for k in live}
        for key, (pos, ops, rival) in live.items():
            a, n, charge = actions[key]
            b, path, log, used, num = active[key]
            if ops:
                assert a in ops, (key, path.hex(), ops, a)
                apply(b, side, int(a))
                used[rival] += charge
                num[rival] += 1
            active[key][1] = path + bytes([a])
            log.append(f"{n}/{charge:.1f}")
        if t % 12 == 0:
            print(kind, t, len(active), flush=True)
    assert len(games) == sum(2 * x[2] for x in plan)
    for p in engines.values():
        p.close()
    write(dest, gzip.compress("".join(sorted(games)).encode(), mtime=0))


def endgame():
    records = list(generate(689524, 1024))
    boards = [r[:2] for r in records]
    moves, avg, _, _ = vote(boards)
    decisions = [moves]
    for a in (1, 2, 3):
        req = [
            (*p, 698000 + i, 0, 100, 0, int(moves[i]) if a != 2 else 64, int(a != 1))
            for i, p in enumerate(boards)
        ]
        decisions.append([m for m, n, c in engine(req)])
    decisions.append(avg)
    exact = value.archive.call("inspect", raw(boards))
    rows = []
    for (_, _, path), line, m in zip(
        records, exact.splitlines(), zip(*decisions), strict=True
    ):
        values = list(map(int, line.split()))
        scores = dict(zip(values[::2], values[1::2]))
        rows.append(
            [
                path,
                *m,
                *[int(scores[x] == max(scores.values())) for x in m],
                " ".join(map(str, values)),
            ]
        )
    table(
        "ot-exam.csv",
        "path " + " ".join(names) + " " + " ".join("hit" + a for a in names) + " exact",
        rows,
    )


def check():
    ps = list(generate(689528, 20))
    boards = [r[:2] for r in ps]
    req = [(*p, 703000 + i, 1, 100) for i, p in enumerate(boards)]
    orig = searches(req)
    assert [m for m, n, c in engine([(*p, 0, 64, 0) for p in req])] == [
        orig[p] for p in req
    ]
    from judge import Player, names as earlier

    batch = Player(0, boards)
    y = batch.predictions(0)[earlier.index("local")]
    assert [batch.moves[s][y[s].argmax()] for s in batch.slices()] == policy(boards, 0)[
        0
    ].tolist()
    p = Edax(1)
    for _, _, path in ps[:3]:
        r = bytes.fromhex(path)
        b, s = replay(8, [-1 if a == 64 else a for a in r])
        assert p.choose(r) in options(b, s)
    p.close()
    print("verified", flush=True)


if __name__ == "__main__":
    check()
    if "check" in sys.argv:
        sys.exit()
    run(
        "core",
        [
            (a, o, n)
            for a in range(5)
            for o, n in [
                ("random", 24),
                ("30", 48),
                ("100", 96),
                ("300", 64),
                ("ab", 32),
            ]
        ],
    )
    endgame()
    run("external", [(a, o, 12) for a in range(5) for o in ["edax1", "edax3", "net"]])
    run("standard", [(a, "100", 8) for a in range(5)])
    run("clock", [(a, "time", 12) for a in [1, 2, 3]])
    run(
        "deep",
        [
            (a, o, n)
            for a in range(5)
            for o, n in [("1000", 24), ("3000", 8), ("10000", 4)]
        ],
    )
