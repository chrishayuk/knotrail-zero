"""Two players, equal process CPU for each turn, both colours. US 0: no search. python3 results/general/match.py NAME A B US PAIRS SHARDS [SEED]"""
import json, random, runpy, sys, multiprocessing as mp
from pathlib import Path
from statistics import mean, stdev
sys.path[:0] = ["foundation/cup", "neural"]


def starts(n, seed):
    """Two random moves after openings that Championship 1 has already used. For development only."""
    import c
    # A reserved position stays unplayed, whatever order of moves leads to it.
    reserve = runpy.run_path("scripts/crossover-reserve.py")
    key, seen = reserve["key"], {reserve["key"](s) for s in reserve["held"]}
    roots, rng, out = c.panel(), random.Random(seed), []
    while len(out) < n:
        s = rng.choice(roots)
        for _ in range(2):
            s += str(rng.choice(c.legal(c.position(s))))
            if c.result(c.position(s)) is not None:
                break
        else:
            k = key(s)
            if k not in seen:
                seen.add(k); out.append(s)
    return out


def permitted(s):
    """The check that Zero is given: win now, else block, and never play under a winning square of the opponent."""
    import c
    moves, wins, safe = c.legal(s), [], []
    for m in moves:
        q = c.play(s, m)
        if c.result(q) is not None and c.result(q) != 0:
            wins.append(m)
        elif c.result(q) is not None or not any(c.result(c.play(q, r)) not in (None, 0) for r in c.legal(q)):
            safe.append(m)
    return wins or safe or moves


def work(job):
    a, b, us, part, seed = job
    import c
    def choose(role, line, credit, ply, i):
        if role.startswith("deep"):
            m, depth, t, *_ = c.ask(["work/arena/" + role], f"{credit} {line}").split()
            return int(m), int(depth), float(t)
        if us == 0:  # nobody searches
            if role == "arena-checked":  # the network with the check that Zero is given
                r = c.ask(["work/iii/external"], f"0 0 {line}", "work/cup/check").split()
                return max(permitted(c.position(line)), key=lambda a: float(r[1 + a])), 0, 0.
            assert role == "arena" or "direct" in role, role
            m, *_ = c.choose(role, line, (seed * 1000 + i) * 100 + ply, 0, 0)
            return m, 0, 0.
        return c.choose(role, line, (seed * 1000 + i) * 100 + ply, 0, credit)
    if us:
        for r in (a, b):
            for _ in range(3): choose(r, "33322", 2000, 5, 0)
    out = []
    for i, root in part:
        pair = []
        for seat in (0, 1):
            line, credit, log = root, [0., 0.], []
            while (res := c.result(c.position(line))) is None:
                side = len(line) % 2
                role = a if side == seat else b
                credit[side] += us
                m, k, t = choose(role, line, max(1, round(credit[side])), len(line), i)
                assert m in c.legal(c.position(line)), (role, line, m)
                credit[side] -= t
                log.append((k, t)); line += str(m)
            pair.append([line, res * (-1) ** ((seat + len(line)) % 2), log])
        out.append((i, root, pair))
    return out


if __name__ == "__main__":
    name, a, b, us, n, k, *rest = sys.argv[1:]
    us, n, k = int(us), int(n), int(k); seed = int(rest[0]) if rest else 7001
    todo = list(enumerate(starts(n, seed)))
    with mp.get_context("spawn").Pool(k) as pool:
        rows = sorted(x for r in pool.map(work, [(a, b, us, todo[j::k], seed) for j in range(k)]) for x in r)
    Path(f"work/arena/{name}.json").write_text(json.dumps(rows))
    pts = [50 + 25 * (p[0][1] + p[1][1]) for *_, p in rows]
    flat = [g[1] for *_, p in rows for g in p]
    d = 1.96 * stdev(pts) / n ** .5
    cost = [[], []]; depth = [[], []]
    for _, root, p in rows:
        for seat, (line, _, log) in enumerate(p):
            for j, (q, t) in enumerate(log):
                w = (len(root) + j + seat) % 2; cost[w].append(t); depth[w].append(q)
    print(name, a, "v", b, us, "us", f"{flat.count(1)}/{flat.count(0)}/{flat.count(-1)}", f"{mean(pts):.2f} [{mean(pts)-d:.2f}, {mean(pts)+d:.2f}]",
          "cpu", [round(mean(x)) for x in cost], "mean work", [round(mean(x), 1) for x in depth])
