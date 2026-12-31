"""Assessment only. Never imported by the fitter. Uses Pascal Pons's standalone solver."""

from examine import *

assert not disc
original = Path(os.getenv("RC2_PONS", "../../work/crossover"))


def assess():
    panel = read(Z / "c-solve.gz")
    frozen = read(Z / "c-frozen.gz")
    banks = frozen["fits"]
    assert all(cold(h) == b for h, b in enumerate(banks))
    candidates = {}
    aliases = []
    for b in banks:
        a = {}
        for arm, d in b.items():
            if arm.startswith("mask"):
                continue
            k = digest(d)
            if k not in candidates:
                candidates[k] = compile_player(d)
            a[arm] = list(candidates).index(k)
        aliases.append(a)
    fs = list(candidates.values())

    def decisions(p):
        s = replay(p)
        return list(map(lambda f: f(s), fs))

    historical = original / "pons.json"
    assert (
        hashlib.sha256(historical.read_bytes()).hexdigest()
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    examined = []
    with rival() as arena:
        for r in read(historical)["positions"]:
            line = r["moves"]
            p = bytes(map(int, line)).hex()
            scores = r["scores"]
            d = decisions(p)
            output = arena(line)
            ans = max(moves(replay(p)), key=output.__getitem__)
            assert all(scores[m] != -1000 for m in d)
            examined.append(
                [p, d, [sign(t) if t != -1000 else None for t in scores], ans]
            )
    ref = read(Path("foundation/cup/results/pons.json"))
    for name, action in [
        ("direct", lambda r: r[1][aliases[0]["A"]]),
        ("arena", lambda r: r[3]),
    ]:
        code = "".join(str(action(r)) for r in examined)
        assert hashlib.sha256(code.encode()).hexdigest() == ref[name]["actions_sha256"]
    save(Z / "c-old.gz", dict(aliases=aliases, rows=examined))
    print("historical pins matched", flush=True)
    book = original / "7x6.book"
    assert (
        hashlib.sha256(book.read_bytes()).hexdigest()
        == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
    )
    for j in (5, 4, 3, 2, 1, 0):
        path = Z / f"c-exact{j}.gz"
        if path.exists():
            continue
        queries = ["".join(str(t + 1) for t in bytes.fromhex(p)) for p in panel[j]]
        output = subprocess.check_output(
            [Y / "pons", "-a", "-w", "-b", book],
            input="".join(q + "\n" for q in queries),
            text=True,
            timeout=180,
        )
        data = []
        for p, q, line in zip(panel[j], queries, output.splitlines(), strict=True):
            t = line.split()
            if q:
                assert t.pop(0) == q
            assert len(t) == 7
            v = [None if x == "-1000" else sign(int(x)) for x in t]
            assert [m for m, y in enumerate(v) if y != None] == list(moves(replay(p)))
            data.append([p, decisions(p), v])
        save(path, data)
        print("exact", j, flush=True)


def proof(p, f):
    log = []

    def check(s, turn):
        if not moves(s):
            return margin(s) * turn > 0
        if turn > 0:
            a = f(s)
            log.append(a)
            if len(log) > 100000:
                raise OverflowError()
            return check(play(s, a), -1)
        children = [play(s, a) for a in moves(s)]
        # Opponent move order is ascending column.
        return all(check(b, 1) for b in children)

    try:
        win = check(replay(p), 1)
        return [bytes(log).hex(), int(win)]
    except OverflowError:
        return [None, None]


def certify():
    banks = read(Z / "c-frozen.gz")["fits"]
    combined = {}
    mapping = []
    for b in banks:
        mx = {}
        for a in [
            "A",
            "select",
            "scope",
            "linear16384",
            "expanded4096",
            "backward",
            "deployed",
            "continuation",
        ]:
            # All later decisions use only the 20–25 rule or the unchanged player.
            k = digest(b[a][2])
            if k not in combined:
                combined[k] = compile_player(b[a])
            mx[a] = list(combined).index(k)
        mapping.append(mx)
    rows = []
    for i, p in enumerate(read(Z / "c-solve.gz")[3]):
        if i % 8 == 0:
            guard()
        rows.append([p, [proof(p, f) for f in combined.values()]])
    save(Z / "c-proof.gz", dict(aliases=mapping, rows=rows))


if __name__ == "__main__":
    assess()
    certify()
