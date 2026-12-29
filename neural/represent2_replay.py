"""Independent audit of the teacher targets and neural control, with only NumPy.

Decode columns directly. Use double precision matrix products with batch
normalisation folded into the filters. Check both fresh decision vectors.
"""

from pathlib import Path

import numpy as np

lab = Path("work/represent2")
root = Path("results/represent2")


def targets():
    examples = (lab / "examples.txt").read_text().splitlines()
    assert len(examples) == 71382
    outcome = dict(
        row.split() for row in Path("work/privileged/fit.txt").read_text().splitlines()
    )
    mirror = str.maketrans("0123456", "6543210")
    pairs = 0
    for i in range(0, len(examples), 2):
        game, s, m = examples[i].split()
        assert examples[i + 1].split() == [game, s.translate(mirror), m[::-1]]
        values = outcome[s]
        best = max(values, key="XLDW".index)
        assert m == "".join("X" if a == "X" else str(int(a == best)) for a in values)
        assert "0" in m and "1" in m
        assert all((a == "X") == (s.count(str(c)) == 6) for c, a in enumerate(m))
        pairs += 2 * m.count("1") * m.count("0")
    print(len(examples), "oriented teacher masks verified,", pairs, "preference pairs")


def planes(seq):
    x = np.zeros((len(seq), 6, 7, 3))
    for i, s in enumerate(seq):
        height = [0] * 7
        for j, c in enumerate(map(int, s)):
            x[i, height[c], c, (len(s) - j) % 2] = 1
            height[c] += 1
        for c, h in enumerate(height):
            if h < 6:
                x[i, h, c, 2] = 1
    return x


def network(params):
    def layer(prefix):
        w = params[prefix + ".0.weight"].transpose((2, 3, 1, 0)).reshape(-1, 32)
        p = prefix + ".1."
        scale = params[p + "weight"] / np.sqrt(params[p + "running_var"] + 1e-5)
        bias = params[p + "bias"] - params[p + "running_mean"] * scale
        weights = w * scale

        def apply(x):
            padded = np.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
            blocks = np.lib.stride_tricks.sliding_window_view(
                padded, (3, 3), axis=(1, 2)
            )
            rows = blocks.transpose((0, 1, 2, 4, 5, 3)).reshape(len(x), 6, 7, -1)
            return rows @ weights + bias

        return apply

    start = layer("layers.0")
    blocks = [
        (layer(f"layers.{j}.layers.0"), layer(f"layers.{j}.layers.2"))
        for j in range(2, 5)
    ]

    def forward(x):
        h = np.maximum(0, start(x))
        for a, b in blocks:
            h = np.maximum(0, h + b(np.maximum(0, a(h))))
        field = h @ params["layers.5.weight"].reshape(32) + params["layers.5.bias"][0]
        logits = np.sum(field * x[..., 2], axis=1)
        logits[x[..., 2].sum(axis=1) == 0] = -np.inf
        return logits

    return forward


def replay():
    with np.load(lab / "net-307011.npz", allow_pickle=False) as data:
        model = network({k: v.astype("float64") for k, v in data.items()})
    states = [r.split()[0] for r in (lab / "outcomes.txt").read_text().splitlines()]
    start = len(Path("work/privileged/holdout.txt").read_text().splitlines()) + 6705
    moves = dict(
        row.split() for row in (root / "decisions.txt").read_text().splitlines()
    )
    raw = []
    shared = []
    for i in range(0, len(states), 128):
        x = planes(states[i : i + 128])
        z = model(x)
        raw.extend(z.argmax(1))
        shared.extend((z + model(x[:, :, ::-1, :])[:, ::-1]).argmax(1))
    for mode, decisions in [("net-307011", raw), ("net-reflection", shared)]:
        archived = moves[mode][start : start + len(states)]
        errors = [
            (s, a, b)
            for s, a, b in zip(states, map(int, archived), decisions, strict=True)
            if a != b
        ]
        print(
            mode,
            len(decisions),
            "moves,",
            len(errors),
            "double-precision discrepancies",
            errors[:4],
        )
        assert not errors


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    targets()
    replay()
