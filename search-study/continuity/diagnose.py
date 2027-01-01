"""Only read the already played USE matches. Never imported by a learner."""

from common import use, read, cached, table
from games import capture, initial
from transfer import bit
from portable import scores, marks
from compare import interval
from collections import defaultdict
import numpy as np


def states(path, seat):
    b = initial(8)
    r = []
    for t, a in enumerate(bytes.fromhex(path)):
        side = (-1) ** t
        if len(b) >= 56:
            own = bit(p for p in b if b[p] == side)
            opp = bit(b) ^ own
            ms = [x for x in range(64) if capture(b, 8, x, side)]
            assert a in ms or (not ms and a == 64)
            r.append((t, t % 2 == seat, own, opp, ms, a))
        if a != 64:
            inv = capture(b, 8, a, side)
            assert inv
            b.update(dict.fromkeys([a, *inv], side))
    final = np.sign(sum(b.values()) * (-1) ** len(bytes.fromhex(path)))
    return r, int(final)


def diagnose():
    output = []
    events = []
    for k in range(3):
        panel = {}
        for batch in ["games", "repeat30"]:
            for line in read(use / f"results/{batch}-{k}.gz"):
                if not line.startswith("game,"):
                    continue
                _, j, arm, seat, z, path = line.split(",")
                if arm == "1":
                    panel[int(j), int(seat)] = states(path, int(seat))
        assert len(panel) == 640
        boards = sorted(
            {
                (x, y)
                for r, _ in panel.values()
                for t, us, x, y, ms, a in r
                if len(ms) > 1
            }
        )
        raw = "".join(f"{x} {y}\n" for x, y in boards).encode()
        values = {}
        for key, line in zip(
            boards, cached(f"wdl-{k}.gz", "inspect", k, raw), strict=True
        ):
            pack = list(map(int, line.split()))
            values[key] = dict(zip(pack[::2], pack[1::2]))
        for (j, seat), (r, final) in panel.items():
            v = final
            pairs = []
            for t, us, x, y, ms, a in reversed(r):
                if len(ms) > 1:
                    vals = values[x, y]
                    assert sorted(vals) == ms
                    v = max(vals.values())
                else:
                    v = -v
                    vals = {a: v}
                pairs.append((t, us, x, y, ms, a, vals[a], v))
            pairs.reverse()
            alln = chosen = lost = by_choice = 0
            for first, response, last in zip(pairs, pairs[1:], pairs[2:]):
                t, us, x, y, ms, a, va, best = first
                if not us or va != 1:
                    continue
                u, _, xx, yy, ops, m, vm, vbest = last
                assert best == vbest == 1 and response[-1] == -1
                alln += 1
                choice = len(ms) > 1 and len(ops) > 1
                chosen += int(choice)
                lost += int(vm < 1)
                by_choice += int(choice and vm < 1)
                if vm < 1:
                    assert len(ops) > 1
                    b = {
                        i: 1 if x >> i & 1 else -1
                        for i in range(64)
                        if (x | y) >> i & 1
                    }
                    post = {
                        i: 1 if xx >> i & 1 else -1
                        for i in range(64)
                        if (xx | yy) >> i & 1
                    }
                    target = {p for p, z in values[xx, yy].items() if z == 1}
                    old = {}
                    oldtop = set()
                    if ms:
                        prior = scores(k, 8, b, 1, ms, marks(b, 8)[-1])
                        old = dict(zip(ms, prior))
                        left = [p for p in ops if p in old]
                        oldtop = {
                            p for p in left if old[p] == max(old[q] for q in left)
                        }
                    alternatives = []
                    for model in range(3):
                        raw = scores(model, 8, post, 1, ops, marks(post, 8)[-1])
                        leaders = {p for p, w in zip(ops, raw) if w == max(raw)}
                        if model == k:
                            assert m in leaders
                        alternatives.append(bool(target & leaders))
                    events.append(
                        [
                            k,
                            j,
                            seat,
                            t,
                            len(ms),
                            len(response[4]),
                            len(ops),
                            vm,
                            int(bool(target & old.keys())),
                            int(bool(target & oldtop)),
                            int(alternatives[k]),
                            int(any(alternatives)),
                        ]
                    )
            output.append([k, j, seat, alln, chosen, lost, by_choice])
        print(k, len(events), flush=True)
    table("games.csv", "k root seat chances chosen abandoned abandoned_chosen", output)
    table(
        "errors.csv",
        "k root seat ply legal replies next_legal after available earlier_leader tied any_history",
        events,
    )
    x = np.array(output)
    rows = []
    for tag, g in [
        ("all", x),
        ("first", x[x[:, 1] < 8000]),
        ("second", x[x[:, 1] >= 8000]),
    ]:
        for i, kind in enumerate(["all_turns", "both_choices"]):
            counts = defaultdict(lambda: np.zeros(2))
            for r in g:
                counts[r[1]] += r[[3 + i, 5 + i]]
            n, m = np.array(list(counts.values())).T
            rate = m.sum() / n.sum()
            err = interval(((m - rate * n) / n.mean() * 100).tolist())[2]
            rows.append(
                [
                    tag,
                    kind,
                    len(g),
                    sum(g[:, 3 + i] > 0),
                    sum(g[:, 5 + i] > 0),
                    int(n.sum()),
                    int(m.sum()),
                    100 * rate,
                    100 * rate - err,
                    100 * rate + err,
                ]
            )
    table(
        "incidence.csv",
        "panel type games eligible affected chances abandoned pct lo hi",
        rows,
    )
    print(rows[:2], np.sum(events, axis=0))


if __name__ == "__main__":
    diagnose()
