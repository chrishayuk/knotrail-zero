"""Independent examination of frozen graph predictions and their dependencies."""

from common_acq import out, sha, save, table, lab, previous
from facts import raw, rules, access, invoke
import numpy as np
import json
import gzip
import tempfile
import random
from pathlib import Path

previous()
from games import game, evaluate  # noqa: E402
from compare import sym, interval  # noqa: E402


def sample(seen, shift, seed=758239, prefix="proofs-"):
    rng = random.Random(seed + int(shift))
    positions = []
    truth = []
    rows = []
    while len(positions) < 512:
        p = game(8, rng, shift)
        if not p:
            continue
        b, counts, counter = evaluate(8, p)
        x, y = [sum(1 << m for m in b if b[m] == side) for side in (1, -1)]
        key = sym(x, y)
        if key in seen:
            continue
        seen.add(key)
        positions.append((x, y))
        stable = sum(1 << m for m in b if m not in counter)
        truth.append(stable)
        rows.append(
            [bytes(m if m >= 0 else 64 for m in p).hex(), stable, counts, counter]
        )
    save(
        prefix + str(int(shift)) + ".gz",
        gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), mtime=0),
    )
    print("exam", shift, len(rows), sum(r[2][0] for r in rows), flush=True)
    return positions, np.array(truth, dtype=np.uint64)


def reference(positions, terms):
    # Different execution mechanism: use 8x8 arrays and enumerate cell offsets.
    n = len(positions)
    x, y = (
        np.unpackbits(
            np.array(positions, dtype="<u8").view("u1"), axis=1, bitorder="little"
        )
        .reshape(n, 2, 8, 8)
        .astype(bool)
        .transpose(1, 0, 2, 3)
    )
    zero = np.zeros_like(x)
    prior = {4: zero}
    before = zero
    out = [np.zeros(n, dtype=np.uint64)]
    dirs = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]
    for idx, (src, a, b, *_) in enumerate(terms):
        known = prior[src]
        nxt = before.copy()
        for me, them in [(x, y), (y, x)]:
            fields = np.pad(
                np.stack((zero, me, them, ~(x | y), me & known, them & known)),
                ((0, 0), (0, 0), (1, 1), (1, 1)),
            )
            fields[0] = True
            fields[0, :, 1:-1, 1:-1] = False
            for turn in range(0, 8, 2):
                for sign in (-1, 1):

                    def get(code):
                        r, c = dirs[(sign * (code % 8) + turn) % 8]
                        return fields[code // 8, :, 1 + r : 9 + r, 1 + c : 9 + c]

                    nxt |= me & get(a) & get(b)
        prior[300 + idx] = nxt
        before = nxt
        out.append(
            np.packbits(nxt.reshape(n, 64), axis=1, bitorder="little")
            .view("<u8")
            .ravel()
        )
    return np.stack(out)


def predictions(k, mode, positions, prefix="persist"):
    name = f"{prefix}-{k}-{mode}"
    terms = rules((out / (name + ".txt")).read_text())
    with tempfile.TemporaryDirectory(dir=lab) as place:
        d = Path(place)
        db = d / "check.sqlite"
        db.write_bytes(gzip.decompress((out / (name + ".sqlite.gz")).read_bytes()))
        (d / "boards").write_bytes(raw(positions))
        invoke("facts-predict", db, d / "boards", d / "outputs")
        observed = np.fromfile(d / "outputs", dtype="<u8").reshape(-1, len(positions))[
            ::-1
        ]
    assert np.array_equal(reference(positions, terms), observed)
    assert not np.any(observed[:-1] & ~observed[1:])
    return observed


def count(v):
    return np.array([int(x).bit_count() for x in v])


def check():
    files = json.loads((out / "persistence.json").read_text())
    assert len(files) == 18 and all(sha(out / name) == h for name, h in files.items())
    rows = []
    contrasts = []
    seen = set()
    for family in (0, 1):
        boards, truth = sample(seen, family)
        total = count(truth)
        scores = {}
        for k in range(3):
            for mode in access:
                pred = predictions(k, mode, boards)
                for step, p in enumerate(pred):
                    right = count(p & truth)
                    wrong = count(p & ~truth)
                    previous = pred[max(0, step - 1)]
                    rows.append(
                        [
                            family,
                            k,
                            mode,
                            step,
                            len(boards),
                            total.sum(),
                            right.sum(),
                            wrong.sum(),
                            (right - count(previous & truth)).sum(),
                            int((wrong > 0).sum()),
                        ]
                    )
                scores.setdefault(mode, []).append(right)
        for baseline in access[:2]:
            delta = (np.stack(scores["chain"]) - np.stack(scores[baseline])).mean(0)
            contrasts.append(
                [
                    family,
                    baseline,
                    *interval(delta.tolist()),
                    int((delta > 0).sum()),
                    int((delta < 0).sum()),
                ]
            )
    table(
        "claims.csv",
        "shift fit mode wave games permanent correct refuted extra affected",
        rows,
    )
    table(
        "persistence-contrasts.csv",
        "shift ref extra_per_game lower upper improved worse",
        contrasts,
    )


if __name__ == "__main__":
    check()
