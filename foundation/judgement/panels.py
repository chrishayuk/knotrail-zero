"""Generate only after the comparator files are frozen."""

from judge_data import g, out, lab, seeds
from foundation.judgement.fit import seal
from origins import training, screening, exams, fetch, lab as previous


def excluded():
    f = previous / "excluded.gz"
    if not f.exists():
        f = lab / "excluded.gz"
    seen = set(g.load(f))
    for k, _, _ in training() + screening() + exams():
        for root, _ in fetch(k):
            g.mark(seen, bytes.fromhex(root), True)
    return seen


def starts():
    seen = excluded()
    for i, seed in enumerate(seeds):
        rng = g.Random(seed)
        yield (
            i,
            [bytes(g.fresh(rng, seen, 8 + 8 * (j % 2))[0]).hex() for j in range(256)],
        )


if __name__ == "__main__":
    assert seal() == g.load(out / "seal.json")
    native = previous / "native/branches"
    assert native.is_file()
    for i, roots in starts():
        records = []
        for k in range(16):
            subset = roots[k * 16 : k * 16 + 16]
            f = lab / f"block{i}-{k}.gz"
            if not f.exists():
                rows = [[r, g.query(r, range(12), binary=native)] for r in subset]
                g.write(f, [g.digest(rows), rows])
            ck, rows = g.load(f)
            assert ck == g.digest(rows) and [r for r, _ in rows] == subset
            records.extend(rows)
            print(i, k, flush=True)
        g.write(out / f"exam{i}.gz", records)
