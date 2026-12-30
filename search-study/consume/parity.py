"""Exact score parity on every legal action. Replay native graph with the teacher cleared."""

from shared_v import work, table, graph
from train import rows, pack, call
from fast import names, sources, export, call as player
from assess import infer, levels, programs
from mine import layers, codebook
import numpy as np
import tempfile
from pathlib import Path
import sys


def reference(xy):
    book = codebook(programs[2])
    rules = levels()[2]["2048"]["links"]
    for a, b in xy:
        board = {j: 1 if a >> j & 1 else -1 for j in range(64) if (a | b) >> j & 1}
        yield infer(board, layers(board, book)["links"], rules)[-1]


def compare(k, lines):
    xy = [tuple(map(int, r.split()[2:4])) for r in lines]
    n = len(xy)
    counts = [(len(r.split()) - 4) // 2 for r in lines]
    m = sum(counts)
    z = player(k, "details", xy)
    data = [
        np.array(list(map(int, row.split())), dtype=object).reshape(len(names), 1 + c)
        for row, c in zip(z, counts, strict=True)
    ]
    scores = np.concatenate([arr[:, 1:] for arr in data], axis=1).astype("i")
    masks = np.stack([arr[:, 0] for arr in data], axis=1).astype(np.uint64)
    assert np.array_equal(masks[3], graph(xy, f"review-{k % 3}-chain")[-1])
    assert np.array_equal(masks[4], np.array(list(reference(xy)), np.uint64))
    with tempfile.TemporaryDirectory(dir=work) as d:
        src = Path(d) / "inputs"
        dst = Path(d) / "pred"
        src.write_bytes(pack(k, lines))
        for j, (arm, source) in enumerate(zip(names, sources)):
            if j in (0, 9, 10, 11):
                continue
            how = "drop" if j == 7 else "clear" if j == 8 else "full"
            call("use-test", work / f"learning-{k}.sqlite", source, src, dst, how)
            v = dst.read_bytes()
            upstream = np.frombuffer(v[: 4 * m], "<i4")
            observations = np.frombuffer(v[4 * m :], "<u8").reshape(3, n)
            assert np.array_equal(observations[0], masks[7 if j == 7 else 3])
            assert np.array_equal(observations[1], masks[2])
            assert np.array_equal(observations[2], masks[4])
            assert np.array_equal(upstream, scores[j]), (
                k,
                arm,
                (upstream != scores[j]).sum(),
                np.max(abs(upstream - scores[j])),
            )
    return [k, n, m, 8 * m]


if __name__ == "__main__":
    stats = []
    for k in range(int(sys.argv[1])):
        export(k)
        stats.append(compare(k, rows(k)[::31]))
        print(stats[-1], flush=True)
    if len(stats) == 6:
        table("parity.csv", "stream boards legal_actions scores", stats)
