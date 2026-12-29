"""Independent NumPy execution of the nominated lookup, with exact score checks.

Compute addresses from arrays of ordinary grid cells. The Rust bitboard
interpreter remains untouched. This reader is specific to the spread program.
"""

from pathlib import Path
import json
import subprocess
import numpy as np

from represent2_pack import decode
from represent2_depth import lab, root
from represent2_mine import exe
from represent2_scores import table
from represent_models import check
from privileged_data import save


def geometry(shapes):
    edges = set()
    for pattern in np.frombuffer(shapes, dtype="<u8"):
        p = [(j % 8, j // 8) for j in range(48) if (int(pattern) >> j) & 1]
        for direction in (-1, 1):
            for i in range(7):
                for j in range(6):
                    points = [(i + direction * x, j + y) for x, y in p]
                    if all(0 <= a < 7 and b < 6 for a, b in points):
                        edges.add(tuple(sorted(b * 7 + a for a, b in points)))
    return np.array(sorted(edges))


def histogram(k):
    return [
        (i, j, m)
        for i in range(k + 1)
        for j in range(k + 1 - i)
        for m in [*range(k + 1 - i - j), None]
    ]


def indices(rows, cols, span):
    d = np.arange(-span, span + 1)
    x = cols[:, None, None] + d[None, None, :]
    y = rows[:, None, None] + d[None, :, None]
    return np.where((x >= 0) & (x < 7) & (y >= 0) & (y < 6), 7 * y + x, 42).reshape(
        len(rows), -1
    )


def fields(lines, edges):
    n = len(lines)
    occupied = np.zeros((n, 43), np.uint8)
    occupied[:, 42] = 3
    h = np.zeros((n, 7), int)
    for i, line in enumerate(lines):
        for t, c in enumerate(map(int, line)):
            occupied[i, h[i, c] * 7 + c] = 1 + (len(line) - t) % 2
            h[i, c] += 1
    ix, col = np.nonzero(h != 6)
    row = h[ix, col]
    legal = np.zeros_like(occupied)
    legal[ix, row * 7 + col] = 1
    raw = indices(row, col, 3)
    near = indices(row, col, 1)
    data = occupied[:, edges]
    own = (data == 1).sum(-1)
    other = (data == 2).sum(-1)
    available = legal[:, edges].sum(-1)
    bins = histogram(edges.shape[1])
    hist = np.zeros((n, 43, len(bins)), np.uint8)
    for b, (us, them, free) in enumerate(bins):
        hit = (own == us) & (other == them)
        if free is not None:
            hit &= available == free
        j, k = np.nonzero(hit)
        np.add.at(hist[:, :, b], (j[:, None], edges[k]), 1)
    local = hist[ix[:, None], near, :].transpose(0, 2, 1).reshape(len(ix), -1)
    return (
        ix,
        col,
        np.concatenate(
            [occupied[ix[:, None], raw], legal[ix[:, None], raw], np.minimum(local, 3)],
            axis=1,
        ),
    )


class Replay:
    def __init__(self, spec):
        self.spec = spec
        code, shapes, tables = decode(Path(spec[0]))
        assert code == "spread" and spec[1] == "share"
        self.edges = geometry(shapes)
        self.refs = np.array([r for r, _ in tables])
        self.scale = 4 ** np.arange(self.refs.shape[1] - 1, -1, -1)
        self.count = len(tables)
        self.addresses = np.arange(len(tables)) * 4 ** self.refs.shape[1]
        self.weights = np.concatenate([w for _, w in tables]).view("<f4")
        self.gates = [
            tuple(map(int, r.split())) for r in Path(spec[2]).read_text().splitlines()
        ]

    def apply(self, lines, visit=None):
        # Execute both orientations independently. Preserve f32 summation order.
        n = len(lines)
        bits = str.maketrans("0123456", "6543210")
        ix, col, x = fields(lines + [s.translate(bits) for s in lines], self.edges)
        z = np.full((2 * n, 7), -np.inf, dtype="<f4")
        address = np.zeros((len(ix), self.count), np.int32)
        for t in self.refs.T:
            address *= 4
            address += x[:, t]
        address += self.addresses.astype(np.int32)
        if visit is not None:
            visit(ix, col, address)
        z[ix, col] = np.cumsum(self.weights[address], axis=1, dtype="<f4")[:, -1]
        z = (z[:n] + z[n:, ::-1]) * np.float32(0.5)
        first = np.zeros(n, dtype=int)
        activated = np.zeros((n, 7), bool)
        for k, (field, mask) in enumerate(self.gates, 1):
            hits = np.zeros((2 * n, 7), bool)
            hits[ix, col] = ((mask >> x[:, field]) & 1).astype(bool)
            assert np.array_equal(hits[:n], hits[n:, ::-1])
            reached = (first == 0) & hits[:n].any(1)
            first[reached] = k
            activated[reached] = hits[:n][reached]
        out = np.where(
            first[:, None] == 0,
            z,
            np.where(activated, np.float32(1), np.float32(-np.inf)),
        )
        return z, out, first


def reference(spec, lines):
    p = subprocess.run(
        [exe, "scores", *spec],
        input="\n".join(lines) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    return np.fromstring(p.stdout, sep=" ", dtype="<f4").reshape(-1, 7)


def run():
    check(root / "players.sha256")
    cfg = json.loads((root / "roster.json").read_text())
    spec = cfg["spec"]["primary"]
    player = Replay(spec)
    assert len(player.edges) == 69
    # Evidence frequency before applying either gate. One occurrence per
    # candidate, table and orientation. Mirrors are already generated by apply.
    fit = [r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()[::2]]
    counts = np.zeros(len(player.weights), np.int32)

    def train(ix, c, addr):
        np.add.at(counts, addr.ravel(), 1)

    for i in range(0, len(fit), 128):
        player.apply(fit[i : i + 128], train)
    assert not np.any((counts == 0) & (player.weights != 0))
    records = []
    limits = [0, 1, 2, 5, 10, 50, 100, 1000, 10**9]
    for a, b in zip(limits, limits[1:]):
        chosen = (a <= counts) & (counts < b)
        records.append(
            [
                a,
                b,
                int(chosen.sum()),
                int(np.count_nonzero(player.weights[chosen])),
                int(counts[chosen].sum()),
            ]
        )
    table("support", "lo hi_exclusive slots active fitting_reads", records)
    states = [r.split()[0] for r in (lab / "outcomes.txt").read_text().splitlines()]
    scores = reference(spec[:2], states)
    expected = reference(spec, states)
    output = []
    coverage = np.zeros(len(limits) - 1, np.int64)

    def on_test(ix, c, addr):
        coverage[:] += np.histogram(counts[addr], bins=limits)[0]

    for i in range(0, len(states), 128):
        lines = states[i : i + 128]
        plain, final, active = player.apply(lines, on_test)
        for got, truth in [(plain, scores), (final, expected)]:
            assert np.array_equal(
                got.view("<u4"), truth[i : i + len(lines)].view("<u4")
            )
        output.extend(
            f"{s} {a} {p} {q}\n"
            for s, a, p, q in zip(
                lines, active, plain.argmax(1), final.argmax(1), strict=True
            )
        )
    save(root / "replay.txt", "".join(output))
    table(
        "read-support",
        "lo hi_exclusive reads_including_bypassed",
        [[a, b, n] for a, b, n in zip(limits, limits[1:], coverage)],
    )
    print(
        "replayed",
        len(output),
        "scores",
        len(output) * 14,
        "slots",
        len(counts),
        "observed",
        int((counts > 0).sum()),
        flush=True,
    )


if __name__ == "__main__":
    run()
