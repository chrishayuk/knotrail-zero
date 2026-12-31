from policy import *
from frame import frame
from itertools import product


def generate():
    pool, omit = frame()
    past = read(L / "dev-roots.gz") + read(L / "hold-roots.gz")
    used = {group(s[:6]) for s in past}
    omit.update(map(group, past))
    rng = Random(7112541)
    roots = []
    for j in range(2):
        for p in pool[420 * j : 420 * (j + 1)]:
            if group(p) in used:
                continue
            suffix = list(product("0123456", repeat=2))
            rng.shuffle(suffix)
            for a, b in suffix:
                if int(a) not in moves(replay(pack(p))) or int(b) not in moves(
                    replay(pack(p + a))
                ):
                    continue
                q = p + a + b
                if group(q) in omit or not moves(replay(pack(q))):
                    continue
                roots.append(q)
                used.add(group(p))
                omit.add(group(q))
                break
            if len(roots) == 160 * (1 + j):
                break
        assert len(roots) == 160 * (1 + j)
    save3("match", roots)
    return roots


def run_game(f, root, seat, k):
    plan = ""
    p = root
    s = replay(pack(p))
    record = []
    while moves(s):
        a = f.lookup(p)[0]
        if len(p) % 2 == seat:
            m, suffix = f.decide(p, k, plan)
            record.append([a, suffix])
            plan = suffix
        else:
            m = a
            if plan:
                plan = plan[1:] if int(plan[0]) == m else ""
        assert m in moves(s)
        s = play(s, m)
        p += str(m)
    return [p[len(root) :], margin(s) * (-1) ** (len(p) + seat), record]


if __name__ == "__main__":
    roots = generate()
    for h in range(6):
        with loadgraph(h) as f:
            logs = {}
            for k in modes:
                check()
                gs = [[run_game(f, p, j, k) for j in range(2)] for p in roots]
                logs[k] = gs
            save3("games" + str(h), logs)
            print(
                h, {k: round(mean(points(z)), 3) for k, z in logs.items()}, flush=True
            )
