"""External opponents, unselected paired games and all-reply examinations only after freeze."""

from train_bands import *


def roots_for_test(other=False):
    seen = prior()
    for h in range(6):
        for rows in read(out / f"{g}{h}-roots.gz"):
            for p in rows:
                k = key(replay(p))
                assert k not in seen
                seen.add(k)
    start = 950500 if disc else 951500
    if other:
        for rows in read(out / f"{g}-exam.json").values():
            for p in rows:
                seen.add(key(replay(p)))
        start += 70
    rng = Random(start)

    def pairs(n):
        return [sample(rng, 8 + 8 * (i % 2), seen) for i in range(n)]

    if other:
        return {"repeat": pairs(512)}
    panels = dict(
        home=pairs(256),
        six=[sample(rng, (60 if disc else 42) - 6, seen) for _ in range(128)],
        absolute=[""],
    )
    if disc:
        panels["eight"] = [sample(rng, 52, seen) for _ in range(128)]
        for i, name in enumerate(["uct", "edax", "azg"]):
            rng = Random(start + i + 5)
            panels[name] = pairs(64)
    return panels


def tree(s, chain):
    stream = []

    def win(b, us):
        ms = moves(b)
        if not ms:
            return (1 if us else -1) * margin(b) > 0
        if us:
            m = pick(b, chain)
            stream.append(m)
            return win(play(b, m), False)
        return all(win(play(b, m), True) for m in ms)

    y = int(win(s, True))
    return [bytes(stream).hex(), y]


def match(p, s, chain, seat, opp):
    path = []
    while ms := moves(s):
        m = (
            ms[0]
            if len(ms) == 1
            else pick(s, chain) if len(path) % 2 == seat else opp(s, bytes(path))
        )
        assert m in ms
        path.append(m)
        s = play(s, m)
    return [bytes(path).hex(), sign(margin(s)) * (-1) ** (len(path) - seat)]


def roster(ps, kind):
    bank = []
    aliases = []
    for p in ps:
        a = {}
        for name, chain in p.items():
            if kind in ["uct", "edax", "azg", "repeat"] and name not in (
                "A",
                "6",
                "16",
                str(levels[-1]),
                "mixed16",
                "scratch16",
            ):
                continue
            if kind in ["uct", "edax", "azg"] and name in ("mixed16", "scratch16"):
                continue
            c = encode(
                chain[:3] if kind == "six" else chain[:4] if kind == "eight" else chain
            )
            if c not in bank:
                bank.append(c)
            a[name] = bank.index(c)
        aliases.append(a)
    return bank, aliases


def run():
    frozen = read(out / f"{g}-freeze.gz")
    repeat = "--repeat" in sys.argv
    exam = out / f"{g}-{'replication' if repeat else 'exam'}.json"
    panels = read(exam) if exam.exists() else roots_for_test(repeat)
    save(exam, panels)
    for kind, paths in panels.items():
        if (kind in ("uct", "edax", "azg")) != ("--external" in sys.argv):
            continue
        bank, aliases = roster(frozen["players"], kind)
        save(out / f"{g}-{kind}.json", aliases)
        rival = None
        if kind == "uct":
            rival = subprocess.Popen(
                ["work/othello/zero-othello"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
            )
        if kind in ["edax", "azg"]:
            sys.path.insert(0, "search-study/twin")
            import rivals

            rivals.lab = work / "rivals"
            if kind == "edax":
                rival = rivals.Edax(1)
        try:
            for i in range(0, len(paths), 32):
                file = out / f"{g}-{kind}-{i}.gz"
                if file.exists():
                    assert [r["root"] for r in read(file)] == paths[i : i + 32]
                    continue
                guard()
                rows = []
                for j, p in enumerate(paths[i : i + 32], i):
                    s = replay(p)
                    if kind in ("six", "eight"):
                        result = [tree(s, c) for c in bank]
                    else:
                        result = []
                        for seat in range(2):

                            @lru_cache(None)
                            def opponent(b, path):
                                if kind == "uct":
                                    seed = 950700000 + j * 1000 + 100 * seat + len(path)
                                    print(
                                        *b,
                                        "uct",
                                        seed,
                                        len(p) // 2 + len(path),
                                        1000,
                                        file=rival.stdin,
                                        flush=True,
                                    )
                                    a, n = map(int, rival.stdout.readline().split())
                                    assert n == 1000
                                    return a
                                if kind == "edax":
                                    return rival.choose(list(bytes.fromhex(p) + path))
                                if kind == "azg":
                                    board = {
                                        q: 1 if b[0] >> q & 1 else -1
                                        for q in range(64)
                                        if (b[0] | b[1]) >> q & 1
                                    }
                                    return rivals.neural([(board, 1, moves(b))])[0]
                                return base(b)

                            result.append(
                                [match(p, s, c, seat, opponent) for c in bank]
                            )
                            opponent.cache_clear()
                    rows.append(dict(root=p, data=result))
                save(file, rows)
                print(g, kind, i, len(bank), round(time.process_time(), 1), flush=True)
        finally:
            if kind == "edax":
                rival.close()
            if kind == "uct":
                rival.stdin.close()
                assert rival.wait(timeout=10) == 0


if __name__ == "__main__":
    run()
