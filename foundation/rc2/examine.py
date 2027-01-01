"""Open frozen players in a different process before test. Both opening seats share the same rule."""

from train import *
from contextlib import contextmanager


def snapshot():
    banks = [cold(h) for h in range(6)]
    save(
        Z / f"{g}-frozen.gz",
        dict(fits=banks, pins=[read(Z / f"{g}-fit{h}.gz")["pin"] for h in range(6)]),
    )
    return banks


def predictions(h):
    data = read(Z / f"o-fit{h}.gz")
    models = data["records"][1]["definition"]["value"]
    tests = read(Z / f"o-train{h}.gz")["check"]
    samples = read(Z / f"o-check-lines{h}.gz")
    log = []
    for p, row in zip(tests, samples, strict=True):
        s = replay(p)
        x = obs(s)
        v = {}
        for a, d in models.items():
            v[a] = [
                max(-1.0, min(1.0, d["bias"] + sum(z[i] * w for i, _, w in d["rule"])))
                for z in x
            ]
        log.append(dict(path=p, est=v, y=[[sign(t) for _, t in b] for b in row]))
    return log


def othello(banks):
    from protocol import frozen

    todo = ["rc", "fixed", "acquired", "joint", "destination", "generic", "select"]
    save(Z / "pred.gz", [predictions(h) for h in range(6)])
    for h, b in enumerate(banks):
        rc = frozen(h)
        players = {a: compile_player(b[a], rc) for a in todo}
        players["fixed1"] = players["fixed"]
        players["acquired1"] = players["acquired"]
        for j in range(3):
            dest = Z / f"o-exam{j}-{h}.gz"
            if dest.exists():
                continue
            tests = read(Z / f"o-test{j}.gz")
            records = []
            for i, p in enumerate(tests):
                if i % 32 == 0:
                    guard()
                s = replay(p)
                record = {}
                for a, f in players.items():
                    record[a] = [
                        game(s, seat, f, int(j != 2), rc, a.endswith("1"))
                        for seat in range(2)
                    ]
                    if a in (
                        "rc",
                        "destination",
                        "generic",
                        "joint",
                        "acquired",
                        "fixed",
                    ):
                        record["reset-" + a] = [
                            game(s, seat, f, int(j != 2), rc, False, True)
                            for seat in range(2)
                        ]
                records.append(record)
            save(dest, records)
            print("saved", h, j, flush=True)


@contextmanager
def rival():
    lab = Path(os.getenv("RC2_ARENA", "../foundation-learn/work/long"))
    for line in (
        Path("foundation/native-clock/inputs.sha256").read_text().splitlines()[-2:]
    ):
        sha, name = line.split()
        assert hashlib.sha256((lab / name).read_bytes()).hexdigest() == sha
    engine = subprocess.Popen(
        ["work/iii/external"], cwd=lab, text=True, stdin=-1, stdout=-1
    )

    @lru_cache(150000)
    def direct(path):
        print("0 0", path, file=engine.stdin, flush=True)
        v = list(map(float, engine.stdout.readline().split()))
        assert len(v) == 8
        return v[1:]

    try:
        yield direct
    finally:
        engine.stdin.close()
        assert engine.wait() == 0


def versus(p, s, player, seat, arena):
    path = "".join(map(str, bytes.fromhex(p)))
    seq = []
    changes = 0
    while ms := moves(s):
        if len(seq) % 2 == seat:
            m = player(s)
            changes += m != base(s)
        elif arena is None:
            m = base(s)
        else:
            logits = arena(path)
            m = max(ms, key=logits.__getitem__)
        assert m in ms
        seq.append(m)
        path += str(m)
        s = play(s, m)
    return [bytes(seq).hex(), margin(s) * (-1) ** (len(seq) + seat), changes]


def connect(banks):
    arms = [
        "A",
        "select",
        "scope",
        "linear256",
        "linear1024",
        "linear4096",
        "linear16384",
        "expanded256",
        "expanded1024",
        "expanded4096",
        "value",
        "deployed",
        "backward",
        "continuation",
    ]
    unique = {}
    order = []
    for b in banks:
        row = {}
        for a in arms:
            k = digest(b[a])
            if k not in unique:
                unique[k] = compile_player(b[a])
            row[a] = list(unique).index(k)
        order.append(row)
    save(Z / "c-alias.json", order)
    with rival() as arena:
        for j in range(2):
            tests = read(Z / f"c-test{j}.gz")
            for i in range(0, len(tests), 16):
                guard()
                path = Z / f"c-exam{j}-{i}.gz"
                if path.exists():
                    continue
                rows = []
                for p in tests[i : i + 16]:
                    s = replay(p)
                    rows.append(
                        [
                            [
                                [versus(p, s, f, seat, r) for seat in (0, 1)]
                                for f in unique.values()
                            ]
                            for r in [arena, None]
                        ]
                    )
                save(path, rows)
                print("arena", j, i, arena.cache_info(), flush=True)


if __name__ == "__main__":
    banks = snapshot()
    (othello if disc else connect)(banks)
