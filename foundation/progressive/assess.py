"""Locked assessment after all models are pinned. Score opposite seats from identical roots."""

from play import *

from contextlib import contextmanager

fixed = ["A", "six", "rc", "learned"]
tests = [
    *fixed,
    "context",
    "scatter",
    "shared_cut",
    "shared_gate",
    "private",
    *names,
    "cut20",
    "cut24",
    "cut28",
    "solo0",
    "solo1",
    "solo2",
    "solo3",
]


def manifests():
    seen = excluded()

    def add(p):
        k = key(replay(p))
        assert k not in seen
        seen.add(k)

    for r in read(R / "training.gz"):
        for p in r["dev"]:
            add(p)
        for paths in r["bands"]:
            for p in paths:
                add(p)
    panels = {}
    for j, kind in enumerate(["one", "two", "uct300", "uct1000", "azg", "edax"]):
        rng = Random(961500 + j)
        panels[kind] = [
            sample(rng, 8 + 8 * (i % 2), seen) for i in range(256 if j < 2 else 128)
        ]
    rng = Random(961600)
    panels["local"] = [
        [
            [sample(rng, 60 - (17 + j * 4 + i % 4), seen, True) for i in range(128)]
            for j in range(4)
        ]
        for h in range(6)
    ]
    save(R / "exam.gz", panels)
    return panels


@contextmanager
def challenger(kind):
    engine = None
    if kind.startswith("uct"):
        engine = subprocess.Popen(
            ["work/othello/zero-othello"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
    if kind in ["azg", "edax"]:
        sys.path.insert(0, "search-study/twin")
        import rivals

        rivals.lab = work / "rivals"
        if kind == "edax":
            engine = rivals.Edax(1)

    def respond(b, path, p, seat, idx):
        if kind.startswith("uct"):
            n = int(kind[3:])
            seed = 962000000 + n * 1000 + idx * 1000 + 100 * seat + len(path)
            print(
                *b,
                "uct",
                seed,
                len(p) // 2 + len(path),
                n,
                file=engine.stdin,
                flush=True,
            )
            a, count = map(int, engine.stdout.readline().split())
            assert count == n
            return a
        if kind == "edax":
            return engine.choose(list(bytes.fromhex(p) + path))
        if kind == "azg":
            board = {
                q: 1 if b[0] >> q & 1 else -1
                for q in range(64)
                if (b[0] | b[1]) >> q & 1
            }
            return rivals.neural([(board, 1, moves(b))])[0]
        return base(b)

    try:
        yield respond
    finally:
        if kind == "edax":
            engine.close()
        if kind.startswith("uct"):
            engine.stdin.close()
            assert engine.wait(timeout=15) == 0


def handoff(s, seat, record):
    # Keep the actual path until the first position in the final 16. Replace only our suffix.
    path = bytes.fromhex(record[0])
    n = 0
    while n < len(path) and empty(s) > 16:
        s = play(s, path[n])
        n += 1
    ended = int(not moves(s))
    alt = bytearray(path[:n])
    while ms := moves(s):
        a = base(s)
        s = play(s, a)
        alt.append(a)
    v = sign(margin(s)) * (-1) ** (len(alt) - seat)
    return [alt.hex(), v, n, ended]


def games(kind, panels, players):
    internal = kind in ["one", "two"]
    aliases = []
    bank = []
    for ps in players:
        ids = {}
        for a in tests if internal else fixed:
            q = ps[a]
            if q not in bank:
                bank.append(q)
            ids[a] = bank.index(q)
        aliases.append(ids)
    save(R / f"{kind}.json", aliases)
    starts = panels[kind]
    with challenger(kind) as respond:
        for off in range(0, len(starts), 16):
            file = R / f"{kind}-{off}.gz"
            if file.exists():
                assert [r["root"] for r in read(file)] == starts[off : off + 16]
                continue
            guard()
            rows = []
            for idx, p in enumerate(starts[off : off + 16], off):
                s = replay(p)
                both = []
                for seat in [0, 1]:

                    @lru_cache(None)
                    def rival(b, path):
                        return respond(b, path, p, seat, idx)

                    results = [match(s, seat, c, rival) for c in bank]
                    row = dict(games=results)
                    if internal:
                        row["handoff"] = {
                            str(q): handoff(s, seat, results[q])
                            for q in sorted(
                                {
                                    v[name]
                                    for v in aliases
                                    for name in [
                                        "rc",
                                        "learned",
                                        "512",
                                        "context",
                                        "solo0",
                                        "solo1",
                                        "solo2",
                                        "solo3",
                                    ]
                                }
                            )
                        }
                        row["head"] = [
                            match(
                                s,
                                seat,
                                ps["learned"],
                                lambda b, path: action(b, ps["rc"]),
                            )
                            for ps in players
                        ]
                    both.append(row)
                    rival.cache_clear()
                rows.append(dict(root=p, seats=both))
            save(file, rows)
            print(kind, off, len(bank), round(time.process_time(), 1), flush=True)


def local(panels, players):
    for h, ps in enumerate(players):
        for j, paths in enumerate(panels["local"][h]):
            file = R / f"local-{h}-{j}.gz"
            if file.exists():
                continue
            rows = []
            for i, p in enumerate(paths):
                if i % 32 == 0:
                    guard()
                s = replay(p)
                candidates = {
                    a: action(s, ps[a])
                    for a in ["rc", "context", "learned", "private", *names]
                }
                seed = 963000000 + 10000 * h + 1000 * j + i
                lines = {
                    str(m): line(s, m, ps["rc"][0], seed)
                    for m in sorted(set(candidates.values()))
                }
                rows.append(dict(root=p, candidates=candidates, lines=lines))
            save(file, rows)
            print("local", h, j, flush=True)


def all_players():
    bank = [load_fit(h) for h in range(6)]
    totals = [read(R / f"fit-{h}.gz")["totals"] for h in range(6)]
    selected = []
    for h, p in enumerate(bank):

        def utility(k, j=0):
            return sum(r[k][j] for i, r in enumerate(totals) if i != h)

        cut = max(range(16, 33), key=lambda n: utility("cut" + str(n)))
        gate = min(gates, key=lambda x: (-utility("when" + x), utility("when" + x, 1)))
        p["shared_cut"] = p["cut" + str(cut)]
        p["shared_gate"] = p["when" + gate]
        selected.append([cut, gate])
    save(R / "crossfit.json", selected)
    return bank


if __name__ == "__main__":
    assert read(R / "frozen.json") == [
        digest(read(R / f"fit-{h}.gz")) for h in range(6)
    ]
    players = all_players()
    panels = read(R / "exam.gz") if (R / "exam.gz").exists() else manifests()
    for kind in sys.argv[2:] or [
        "one",
        "two",
        "local",
        "uct300",
        "uct1000",
        "edax",
        "azg",
    ]:
        if kind == "local":
            local(panels, players)
        else:
            games(kind, panels, players)
