"""Evaluation only. Re-query the pinned Direct players on the same reached boards."""

from freeze import *
from examine import rival
import time

if __name__ == "__main__":
    data = read(R / "native.gz")
    f = frozen(0)
    rows = []
    with rival() as net:
        for p, pair in zip(data["roots"], data["games"][0], strict=True):
            for seat, (sequence, y) in enumerate(pair):
                s = replay(pack(p))
                t = p
                for i, move in enumerate(sequence):
                    b = max(moves(s), key=net(t).__getitem__)
                    c = f(t, s)
                    assert int(move) == (c if i % 2 == seat else b)
                    rows.append([t, base(s), b, c, i % 2 == seat, y])
                    t += move
                    s = play(s, int(move))
    queries = sorted({x[0] for x in rows})
    convert = lambda p: "".join(str(int(c) + 1) for c in p)
    book = Path(os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book"))
    lookup = {}
    for j in range(0, len(queries), 1024):
        chunk = queries[j : j + 1024]
        raw = subprocess.check_output(
            ["work/rc2/pons", "-a", "-w", "-b", book],
            input="\n".join(map(convert, chunk)) + "\n",
            text=True,
            timeout=270,
        )
        for line, p in zip(raw.splitlines(), chunk, strict=True):
            pos, *v = line.split()
            assert pos == convert(p) and len(v) == 7
            lookup[p] = [None if x == "-1000" else sign(int(x)) for x in v]
        print(len(lookup), flush=True)
    save(R / "compare.gz", [r + [lookup[r[0]]] for r in rows])
