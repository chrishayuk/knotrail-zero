"""Post-freeze causal inspection, including successful and harmful remote reads."""

from logbook import table, save, prior, load, out
from fetch import Address, programs, names, atoms
from diagnostic import population, signals
from lazy import Reader, rays
from verify_judgement import board
from rounds import state
from inspect_pair import witness
from games import replay
import numpy as np
import json
import sys


def square(m):
    return chr(65 + int(m) % 8) + str(1 + int(m) // 8)


def describe(pos, rule, m):
    reader = Reader(board(pos))
    op, g, locus, test, d, _, _, _ = map(int, rule)
    if not reader.get(g, m):
        return []
    y, x = divmod(int(m), 8)
    dy, dx = rays[d]
    trace = []
    for dist in range(1, 8):
        y += dy
        x += dx
        if not (0 <= y < 8 and 0 <= x < 8):
            break
        v = y * 8 + x
        if reader.get(locus, v):
            fired = reader.get(test, v)
            trace.append([square(v), dist, fired])
            if op == 4 or fired:
                break
    return trace


def instructions():
    rows = []
    for k in range(3):
        rules, w = programs(k)
        for a in range(6):
            for i, (r, weight) in enumerate(zip(rules[a], w[a], strict=True)):
                op, g, locus, test, d, s, p, _ = map(int, r)
                assert op == a
                y, x = divmod(s, 15)
                dy, dx = rays[d] if a >= 4 else (y - 7, x - 7) if a == 3 else ("", "")

                def label(i):
                    return "/".join(map(str, atoms[i]))

                rows.append(
                    [
                        k,
                        names[a + 1],
                        i,
                        label(g),
                        label(locus) if a >= 4 else "",
                        label(test) if a != 1 else f"pool-{p}",
                        dy,
                        dx,
                        weight,
                    ]
                )
    table("instructions.csv", "history arm slot gate locator probe dy dx weight", rows)


def old():
    twins = json.loads((prior.out / "counterexample.json").read_text())
    pos = [
        state(
            replay(8, [-1 if x == 64 else x for x in bytes.fromhex(c["path"])])[0],
            (-1) ** len(bytes.fromhex(c["path"])),
        )
        for c in twins
    ]
    pos.extend(state(b, 1) for b in witness())
    rows = []
    for k in range(3):
        b = Address(k, pos)
        feat, z = signals(b, k)
        left, right, first, second = b.slices()
        for a, name in enumerate(names):

            def choose(sl):
                q = z[a, sl]
                return "+".join(square(m) for m in b.moves[sl][q == q.max()])

            changed = 0 if a == 0 else (feat[left, a - 1] != feat[right, a - 1]).sum()
            rows.append(
                [
                    k,
                    name,
                    changed,
                    choose(left),
                    choose(right),
                    choose(first),
                    choose(second),
                ]
            )
    table(
        "regression.csv",
        "history arm different_signals left right first after_B7",
        rows,
    )


def inspect(panel):
    tag = panel + "-ordinary"
    states, ids, labels = population(tag)
    positions = load(tag + ".gz")
    paths = (out / f"{panel}.txt").read_text().splitlines()
    examples = {}
    report = []
    for k in range(3):
        rules, w = programs(k)
        for arm, control in [(5, 9), (6, 8)]:
            positive = negative = changed = exposed = 0
            for start in range(0, len(states), 2048):
                b = Address(k, states[start : start + 2048])
                features, z = signals(b, k)
                delta = features[:, arm - 1].astype(float) - features[:, control - 1]
                diff = delta * w[arm - 1] / 64
                for i, sl in enumerate(b.slices()):
                    if not diff[sl].any():
                        continue
                    exposed += 1
                    n = i + start
                    x = z[arm, sl]
                    if np.argmax(x) == np.argmax(z[control, sl]):
                        continue
                    changed += 1
                    value = np.array(list(labels[n].values()))
                    a = x.argmax()
                    alt = z[control, sl].argmax()
                    gain = int(value[a] - value[alt])
                    positive += gain > 0
                    negative += gain < 0
                    if not gain:
                        continue
                    for local, slot in zip(*np.nonzero(diff[sl]), strict=True):
                        # Only the one address response on one action is replaced.
                        adjusted = x.copy()
                        adjusted[local] -= diff[sl][local, slot]
                        other = adjusted.argmax()
                        if (
                            other != alt
                            or x[a] <= np.partition(x, -2)[-2]
                            or adjusted[other] <= np.partition(adjusted, -2)[-2]
                        ):
                            continue
                        r = rules[arm - 1, slot]
                        move = b.moves[sl][local]
                        visits = describe(states[n], r, move)
                        if not visits or visits[-1][1] < 2:
                            continue
                        if arm == 6 and len(visits) < 2:
                            continue
                        key = f"{names[arm]}-{'help' if gain > 0 else 'harm'}"
                        rank = abs(gain), visits[-1][1], len(visits)
                        if key in examples and rank <= examples[key][0]:
                            continue
                        path = paths[ids[n]][: 2 * int(positions[n].split()[-1])]
                        b0, s = replay(
                            8, [-1 if x == 64 else x for x in bytes.fromhex(path)]
                        )
                        assert state(b0, s) == states[n]

                        def ref(i):
                            return "/".join(map(str, atoms[i]))

                        examples[key] = (
                            rank,
                            dict(
                                history=k,
                                row=n,
                                path=path,
                                slot=int(slot),
                                action=square(move),
                                gate=ref(r[1]),
                                locator=ref(r[2]),
                                probe=ref(r[3]),
                                direction=rays[r[4]],
                                visits=visits,
                                coefficient=float(w[arm - 1, slot]),
                                chosen=square(b.moves[sl][a]),
                                after_replacement=square(b.moves[sl][other]),
                                wdl={square(m): v for m, v in labels[n].items()},
                                scores=x.tolist(),
                                replaced=adjusted.tolist(),
                            ),
                        )
            report.append(
                [k, names[arm], len(states), exposed, changed, positive, negative]
            )
    table(
        f"{panel}-causal.csv",
        "history arm positions signal_changed move_changed better worse",
        report,
    )
    save(
        f"{panel}-examples.json",
        json.dumps({k: v[1] for k, v in examples.items()}, indent=2) + "\n",
    )


if __name__ == "__main__":
    instructions()
    old()
    inspect(sys.argv[1])
