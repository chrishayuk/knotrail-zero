"""External labels, kept out of discovery and fitting."""

from shared_v import prev, graph, table, load, interval
from assess import batch, levels, infer, programs
from mine import layers, codebook
from games import replay
from transfer import bit
import numpy as np


def grouped():
    for name in ("old", "fresh"):
        yield name, [(b, bit(b) & ~bad, None) for b, _, bad, _, _ in batch(name)]
    for key in [
        "challenge-0",
        "challenge-1",
        *[f"stress-{i}" for i in range(758451, 758455)],
    ]:
        data = []
        for path, a, b, *rest in load(prev / (key + ".gz")):
            board, _ = replay(8, [p if p < 64 else -1 for p in bytes.fromhex(path)])
            data.append(
                (board, b if len(rest) == 3 else a, rest if len(rest) == 3 else None)
            )
        yield key, data


def test():
    books = [codebook(p) for p in programs]
    models = [m["2048"]["links"] for m in levels()]
    rows = []
    for name, data in grouped():
        xy = [
            tuple(bit(p for p in b if b[p] == s) for s in (1, -1)) for b, _, _ in data
        ]
        current = graph(xy)[-1]
        score = []
        for j, (b, t, rec) in enumerate(data):
            z = int(current[j])
            if rec:
                assert z == rec[0]
            masks = {}
            for k, book in enumerate(books):
                old = layers(b, book)["links"]
                m = infer(b, old, models[k])[-1]
                masks[f"links{k}"] = old
                masks[f"witness{k}"] = m
            masks["graph"] = z
            score.append(
                {
                    arm: [
                        t.bit_count(),
                        (v & t).bit_count(),
                        (v & ~t).bit_count(),
                        (v & t & ~z).bit_count(),
                        (z & t & ~v).bit_count(),
                        (v & z & t).bit_count(),
                    ]
                    for arm, v in masks.items()
                }
            )
        for arm in masks:
            arr = np.array([q[arm] for q in score])
            rows.append(
                [name, arm, len(data), *arr.sum(0), *interval(arr[:, 4] - arr[:, 3])]
            )
        print(name, rows[-2], rows[-1], flush=True)
    assert next(r for r in rows if r[:2] == ["old", "witness2"])[3:5] == [5001, 3889]
    assert next(r for r in rows if r[:2] == ["fresh", "witness2"])[3:5] == [
        20004,
        15642,
    ]
    table(
        "coverage.csv",
        "panel method boards permanent correct refuted only_reference only_graph both graph_delta_per_board lower upper",
        rows,
    )


if __name__ == "__main__":
    test()
