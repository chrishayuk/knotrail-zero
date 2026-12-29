"""A separate grid interpreter checks the compiled decisions and learned links."""

from collections import Counter
import numpy as np
from represent_data import lab
from represent_models import lookup, interventions
from represent_structure import obs, arms, path, hub, table, unpack, dtype


def observations(lines):
    grid = np.zeros((len(lines), 6, 7), np.uint8)
    heights = np.zeros((len(lines), 7), int)
    for i, s in enumerate(lines):
        for k, c in enumerate(map(int, s)):
            grid[i, heights[i, c], c] = 1 + (len(s) - k) % 2
            heights[i, c] += 1
    r, c = np.where(heights < 6)
    y = heights[r, c]
    x = np.empty((obs + 256, len(c)), np.uint8)
    for idx in range(143):
        col = c + idx % 13 - 6
        row = y + idx // 13 - 5
        ok = (col >= 0) & (col < 7) & (row >= 0) & (row < 6)
        x[idx] = np.where(ok, grid[r, row % 6, col % 7], 3)
        x[idx + 143] = ok & (heights[r, col % 7] == row)
    return r, c, x


def interpret(name, lines, sample):
    arm = name if name in arms else ("whole" if name == "refit-whole" else "recursive")
    model = np.frombuffer(
        unpack(path(arm, 1024).with_suffix(".packed").read_bytes()), dtype
    )
    r, c, x = sample
    cutoff = len(model)
    if name == "short":
        cutoff = 64
    w = model["leaves"]
    readout = (
        np.fromfile(lab / f"{arm}.refit", "<f4").reshape(256, 256)
        if name.startswith("refit-")
        else w
    )
    scores = np.zeros(len(c), np.float32)
    source = hub(model) if arm == "recursive" else None
    uses = Counter()
    for i, row in enumerate(model[:cutoff]):
        a, b, d, e = row["refs"]
        leaf = ((4 * x[a] + x[b]) * 4 + x[d]) * 4 + x[e]
        value = w[i, leaf]
        active = readout[i, leaf]
        if name == "columns":
            active = np.where(c == i % 7, active, 0)
        scores += active
        if name == "recursive" and i == source:
            uses.update(c[value != 0].tolist())
        x[obs + i] = np.select(
            [value < -0.025, value < 0, value <= 0.025], [0, 1, 2], default=3
        )
        if name == "cut-all" or (name == "cut-hub" and i == source):
            x[obs + i] = 2
    z = np.full((len(lines), 7), -np.inf)
    z[r, c] = scores
    got = "".join(map(str, z.argmax(1)))
    assert got == lookup(name, lines), name
    return uses


def audit():
    records = [r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()]
    sample = records[::19]
    states = observations(sample)
    for name in [*arms, "short", *interventions]:
        counts = interpret(name, sample, states)
        print(name, len(sample), "agree")
        if counts:
            table(
                "reuse",
                "sampled_positions source column nonzero legal",
                [
                    [
                        len(sample),
                        hub(np.fromfile(path("recursive", 1024), dtype)),
                        i,
                        counts[i],
                        int((states[1] == i).sum()),
                    ]
                    for i in range(7)
                ],
            )


if __name__ == "__main__":
    audit()
