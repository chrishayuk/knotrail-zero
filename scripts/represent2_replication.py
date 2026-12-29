"""Replication from random observations with an independent grid rules referee."""

import runpy
from random import Random
from collections import Counter
from represent2_mine import run, root
from represent2_audit import select
from privileged_data import key, save


def line(b, x, y):
    who = b[x, y]
    for dx, dy in ((1, 0), (0, 1), (1, -1), (1, 1)):
        count = 1
        for step in (-1, 1):
            j = step
            while b.get((x + dx * j, y + dy * j)) == who:
                count += 1
                j += step
        if count >= 4:
            return True
    return False


def draws(seed, n, blocked, test=None):
    rng = Random(seed)
    for _ in range(n):
        b = {}
        h = [0] * 7
        prefix = ""
        for ply in range(42):
            legal = [c for c in range(7) if h[c] < 6]
            if ply == 5:
                legal = [c for c in legal if key(prefix + str(c)) not in blocked]
                if not legal:
                    break
            x = rng.choice(legal)
            if test and ply >= 6:
                for c in legal:
                    b[c, h[c]] = ply % 2
                    test(b, c, h[c], line(b, c, h[c]), ply)
                    del b[c, h[c]]
            b[x, h[x]] = ply % 2
            if line(b, x, h[x]) or ply == 41:
                yield prefix
                break
            prefix += str(x)
            h[x] += 1


def templates(shapes):
    result = set()
    for m in shapes:
        p = [(i % 8, i // 8) for i in range(48) if m >> i & 1]
        for dx in (1, -1):
            for a, b in p:
                result.add(
                    tuple(
                        sorted(((x - a) * dx, y - b) for x, y in p if (a, b) != (x, y))
                    )
                )
    return sorted(result)


if __name__ == "__main__":
    blocked = runpy.run_path("scripts/crossover-reserve.py")["used"].copy()
    blocked.update(map(key, (root / "openings.txt").read_text().splitlines()))
    masks = {}
    for seed in range(307020, 307023):
        data = list(draws(seed, 3072, blocked))
        assert len(data) == 3072
        run(str(seed), data)
        masks[seed] = select(str(seed), len(data))
    outcomes = Counter()
    reference = select("full", 2938)
    print(masks, flush=True)
    patterns = templates(reference)

    def audit(b, c, y, terminal, ply):
        forecast = any(
            all(b.get((c + dx, y + dy)) == ply % 2 for dx, dy in shape)
            for shape in patterns
        )
        outcomes[forecast, terminal] += 1

    assert len(list(draws(307023, 4096, blocked, audit))) == 4096
    text = "seed,observations,relationships,masks\n"
    for k, v in masks.items():
        text += f"{k},3072,{len(v)}," + "/".join(f"{m:x}" for m in sorted(v)) + "\n"
    save(root / "replication.csv", text)
    save(
        root / "endings.csv",
        "predicted_line,observed_line,n\n"
        + "".join(
            f"{p},{q},{outcomes[p, q]}\n" for p in (False, True) for q in (False, True)
        ),
    )
    print(outcomes)
