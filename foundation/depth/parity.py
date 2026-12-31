from lab import *
import tempfile

a = read(o.out / "confirm-index.json")["aliases"]
totals = [0, 0, 0]
for h in range(6, 12):
    src = read(o.out / f"history{h}.gz")
    result = read(o.out / "refits.gz")[h - 6]["linear"]
    for j, paths in enumerate(read(o.out / f"roots{h}.gz")):
        states = [replay(p) for p in paths]
        labels = read(o.out / f"tapes{h}-{j}.gz")["withParent"]
        rec = acquire.trial(states, labels, "linear", 928100000 + 10000 * h + 2000 * j)
        assert rec == src["stages"][j]["linear"]
        totals[0] += 1
    code = encode(result)
    with tempfile.TemporaryDirectory(dir=work) as d:
        model = Path(d) / "prefix"
        write_native(model, result)
        roots = []
        actions = []
        for panel in range(2):
            for block in range(8):
                for r in read(o.out / f"new-ends{panel}-{block}.gz"):
                    seq, win = r["players"][a[h - 6]["linear"]]
                    roots.append(r["path"])
                    actions.append(int(seq[:2], 16))
                    stream = iter(bytes.fromhex(seq))

                    def visit(s, us):
                        if not moves(s):
                            return margin(s) * (1 if us else -1) > 0
                        if us:
                            m = pick(s, code)
                            assert m == next(stream)
                            totals[1] += 1
                            return visit(play(s, m), False)
                        return all(visit(play(s, m), True) for m in moves(s))

                    assert (
                        visit(replay(r["path"]), True) == bool(win)
                        and next(stream, None) is None
                    )
            for block in range(16):
                for pair in read(o.out / f"new-starts{panel}-{block}.gz"):
                    for seat, r in enumerate(pair):
                        s = replay(r["path"])
                        path, y = r["players"][a[h - 6]["linear"]]
                        for n, m in enumerate(bytes.fromhex(path)):
                            assert m == (pick(s, code) if n % 2 == seat else base(s))
                            s = play(s, m)
                        assert (
                            not moves(s)
                            and sign(margin(s)) * (-1) ** (len(path) // 2 - seat) == y
                        )
                        totals[2] += 1
        reply = subprocess.check_output(
            [work / "o-player", model], input="\n".join(roots) + "\n", text=True
        )
        assert list(map(int, reply.split())) == actions
    print(h, totals, flush=True)
save(out / "parity.json", totals)
