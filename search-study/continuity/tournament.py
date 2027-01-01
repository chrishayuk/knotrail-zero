import random
import sys
import gzip
from collections import Counter
import numpy as np
from common import old_panels, read, out, store, run, table
from games import initial, replay
from transfer import bit
from compare import sym, interval, check, options, flipped
from learn import Model, Context, names


def generate(repeat=False):
    # Exclude starting boards from the earlier panels and every training game.
    known = set()

    def key(b):
        return sym(*(bit(p for p in b if b[p] == s) for s in (1, -1)))

    from qualify import panels
    from compare import roots, seeds
    from base import util
    from pathlib import Path

    for p in [
        *Path("search-study/iii/records/transfer/s1024").glob("*.exposures"),
        *(util.iv / f"results/{s}/roots.txt" for s in seeds),
        *(util.iv / f"results/channels/{i}.roots" for i in range(3)),
        *util.out.glob("impact-*.roots"),
    ]:
        known.update(
            sym(*map(int, line.split())) for line in p.read_text().splitlines()
        )
    for batch in [
        *roots(True).values(),
        *panels().values(),
        old_panels(),
        old_panels(True),
    ]:
        known.update(key(replay(8, bytes.fromhex(p))[0]) for p in batch.values())
    from common import use

    for k in range(3):
        for file in [out / f"teach-{k}.gz", use / f"results/train-{k}.gz"]:
            for r in read(file):
                a, b = map(int, r.split()[2:4])
                if (a | b).bit_count() == 20:
                    known.add(sym(a, b))
    starts = {}
    if repeat:
        known.update(key(replay(8, bytes.fromhex(v))[0]) for v in generate().values())
    rng = random.Random(678301 if repeat else 677301)
    while len(starts) < (96 if repeat else 128):
        b = initial(8)
        moves = []
        for i in range(16):
            s = (-1) ** i
            ops = options(b, s)
            if not ops:
                break
            a = rng.choice(ops)
            b.update(dict.fromkeys([a, *flipped(b, s, a)], s))
            moves.append(a)
        if len(moves) == 16 and options(b, 1) and key(b) not in known:
            known.add(key(b))
            starts[len(starts)] = bytes(moves).hex()
    store(
        "fresh.txt" if repeat else "starts.txt",
        "".join(f"{j} {p}\n" for j, p in starts.items()),
    )
    return starts


def position(b, s):
    a = bit(p for p in b if b[p] == s)
    return f"{a} {bit(b) ^ a}"


def decode(line):
    data = np.fromstring(line, sep=" ").reshape(-1, 7)
    return data[:, 0].astype(int), data[:, 1:]


def games(k, starts, repeat=False):
    import json
    from forecast import Plan

    arms = [0, 1, 4, 6] if repeat else list(range(len(names)))
    if repeat:
        u = np.array(json.loads((out / f"plan-{k}.json").read_text())["readout"])
        plans = {(j, s): Plan(k) for j in starts for s in [0, 1]}
    model = Model(f"fit-{k}")
    states = {
        (j, arm, s): [replay(8, bytes.fromhex(prefix))[0], prefix, Context(), Counter()]
        for arm in arms
        for j, prefix in starts.items()
        for s in (0, 1)
    }
    lines = []
    for t in range(96):
        side = (-1) ** t
        live = {}
        for key, (b, path, m, c) in states.items():
            j, arm, seat = key
            legal = options(b, side)
            if not legal and not options(b, -side):
                pts = 1 + int(np.sign(sum(b.values()) * (-1) ** seat))
                extension = f" {c['persistent']} {c['abandoned']}" if repeat else ""
                lines.append(
                    f"{j} {arm} {seat} {pts} {path} {c['decisions']} {c['trusted']} {c['changed']} {c['long']}{extension}\n"
                )
            else:
                request = position(b, side)
                if t % 2 != seat:
                    request += (
                        f" {2 * j + seat + 10000 * repeat} {t} {100 if repeat else 30}"
                    )
                live[key] = request, legal
        if not live:
            break
        requests = list(dict.fromkeys(req for req, ops in live.values() if ops))
        answers = dict(
            zip(
                requests,
                run(
                    "engine",
                    k,
                    ("\n".join(requests) + "\n").encode() if requests else b"",
                ).splitlines(),
                strict=True,
            )
        )
        active = {}
        for key, (req, ops) in live.items():
            j, arm, seat = key
            b, path, m, c = states[key]
            if not ops:
                a = 64
                if t % 2 == seat:
                    m = Context()
                    if arm == 6:
                        plans[j, seat] = Plan(k)
            elif t % 2 != seat:
                a = int(answers[req])
            else:
                ms, z = decode(answers[req])
                assert sorted(ops) == ms.tolist()
                pred, frame, trust = model.decide(m, ms, z, len(b) / 64)

                def pick(v):
                    return int(
                        random.Random(f"677404/{j + 10000 * repeat}/{seat}/{t}").choice(
                            ms[v == v.max()].tolist()
                        )
                    )

                if arm == 6:
                    plan = plans[j, seat]
                    bonus = plan.inputs(ms, z, len(b) / 64, pred[1]) @ u
                    a = pick(pred[1] + bonus)
                    trust = plan.bank[a] > 0 and bonus[ms == a].item() > 0
                    if len(ms) > 1:
                        c["persistent"] += int(plan.age[a] > 1)
                        c["abandoned"] += int(
                            plan.bank[ms].max() > 0
                            and plan.bank[a] < plan.bank[ms].max()
                        )
                    plan.save(ms, z, len(b) / 64, a)
                else:
                    a = pick(pred[arm])
                if len(ms) > 1:
                    c.update(
                        decisions=1,
                        trusted=int(trust),
                        changed=int(a != pick(pred[1])),
                        long=int(pick(pred[2]) != pick(pred[3]))
                        if arm != 6
                        else int(plan.age.max() > 1),
                    )
                if arm == 5 and not trust:
                    m = Context()
                m.advance(a, frame)
            if ops:
                assert a in ops
                b.update(dict.fromkeys([a, *flipped(b, side, a)], side))
            active[key] = b, path + f"{a:02x}", m, c
        states = active
    assert len(lines) == len(starts) * 2 * len(arms)
    return "".join(lines).encode()


def main():
    starts = generate()
    scores = np.full((3, len(names), 128, 2), -1)
    telemetry = np.zeros((len(names), 4), int)
    for k in range(3):
        file = f"matches-{k}.gz"
        if not (out / file).exists():
            assert "run" in sys.argv
            store(file, gzip.compress(games(k, starts), mtime=0))
        for line in read(out / file):
            j, a, s, z, path, *counts = line.split()
            j, a, s, z = map(int, [j, a, s, z])
            assert (
                path.startswith(starts[j])
                and check(path, s, None) == z
                and scores[k, a, j, s] == -1
            )
            scores[k, a, j, s] = z
            telemetry[a] += np.array(counts, int)
        print(k, "verified", flush=True)
    assert scores.min() >= 0
    pts = scores.sum(3) * 25
    rows = []
    for i, name in enumerate(names):
        v = pts[:, i]
        rows.append(
            [
                name,
                *interval(v.mean(0).tolist()),
                *interval((v - pts[:, 1]).mean(0).tolist()),
                *v.mean(1),
                *telemetry[i],
            ]
        )
    table(
        "play.csv",
        "arm score lo hi vs_board d_lo d_hi h1 h2 h3 choices gate_open changed_vs_board carry_vs_slow",
        rows,
    )
    print(rows[4], flush=True)


if __name__ == "__main__":
    main()
