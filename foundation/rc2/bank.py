"""Each side earns 800 thread microseconds per placement. Bank across moves on selective arms."""

from guided import *


def contest(proc, p, i, arm, seat):
    s = replay(p)
    path = []
    log = []
    credit = [0.0, 0.0]
    while ms := moves(s):
        ply = len(p) // 2 + len(path)
        side = len(path) % 2
        mode = arm if side == seat else 0
        if ms == (64,):
            m = 64
            log.append([0, 0, 0, 0, 0])
        else:
            saving = mode in (5, 7)
            credit[side] = 800 + (credit[side] if saving else min(0, credit[side]))
            if mode == 7:
                mode = (
                    1
                    if empty(s) <= 16
                    and Random(97490000 + i * 100 + ply).random() < 0.45
                    else 6
                )
            us = max(1, int(min(5000, credit[side])))
            a, n, k, t = query(proc, *s, mode, 974900 + i, ply, us, 0)
            m = int(a)
            credit[side] -= float(t)
            log.append([int(n), int(k), float(t), mode, us])
        assert m in ms
        path.append(m)
        s = play(s, m)
    return [bytes(path).hex(), sign(margin(s)) * (-1) ** (len(path) + seat), log]


if __name__ == "__main__":
    build()
    seen = excluded()

    def block(ps):
        for p in ps:
            seen.add(key(replay(p)))

    for run in read(R / "training.gz"):
        for ps in run["bands"] + [run["dev"]]:
            block(ps)
    for k, v in read(R / "exam.gz").items():
        block(v if k != "local" else [x for sets in v for ps in sets for x in ps])
    for i in range(0, 256, 32):
        block(row["root"] for row in read(R / f"role-{i}.gz"))
    for h in range(6):
        for ps in read(Z / f"o-train{h}.gz").values():
            block(ps)
        block(p for p, _, _ in read(Z / f"o-confirm{h}.gz"))
    for name in ["guided", "o-test0", "o-test1", "o-test2"]:
        block(read(Z / (name + ".gz")))
    first, stop = (256, 768) if "--repeat" in sys.argv else (0, 256)
    rng = Random(974800)
    starts = [sample(rng, 8 + 8 * (i % 2), seen) for i in range(stop)]
    save(Z / "bank.gz", starts[:256])
    if first:
        save(Z / "repeat.gz", starts[first:])
    proc = subprocess.Popen([exe], text=True, stdin=-1, stdout=-1)
    try:
        for j in range(first, stop, 16):
            guard()
            target = Z / f"bank-{j}.gz"
            if target.exists():
                continue
            games = []
            for i in range(j, j + 16):
                games.append(
                    {
                        a: [contest(proc, starts[i], i, a, k) for k in [0, 1]]
                        for a in Random(974850 + i).sample([0, 1, 5, 7], 4)
                    }
                )
            save(target, games)
            print(j, flush=True)
    finally:
        proc.stdin.close()
        assert proc.wait() == 0
