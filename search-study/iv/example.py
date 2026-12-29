"""Render two archived snapshots and recover the longest derivation. No new games."""

import json
import gzip
import numpy as np
from chain import programs, steps
from compare import folder, flipped, write
from persistence import stream


def coord(i):
    return "ABCDEFGH"[i % 8] + str(1 + i // 8)


def replay(path):
    b = {28: 1, 35: 1, 27: -1, 36: -1}
    for t, a in enumerate(bytes.fromhex(path)):
        side = (-1) ** t
        moves = flipped(b, side, a)
        assert moves
        b.update(dict.fromkeys(moves + [a], side))
    return b


def diagram():
    c = json.loads((folder / "counterexample.json").read_text())
    before = replay(c["snapshot"])
    after = replay(c["snapshot"] + c["line"])
    assert (
        c["square"] == 54
        and c["turn"] == 45
        and c["second"] == [47]
        and c["blind"] == [47, 54]
    )
    assert before[54] == after[54] * -1 and all(
        before[j] == after[j] for j in [47, 55, 63]
    )
    pieces = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="606" viewBox="0 0 960 606" role="img" aria-labelledby="t"><title id="t">H6 keeps its colour. G7 changes on turn 45.</title><rect width="960" height="606" fill="#f8f6ed"/>'
    ]

    def label(x, y, size, text, fill="#18312e", face="Helvetica", weight=400):
        pieces.append(
            f'<text x="{x}" y="{y}" fill="{fill}" font-family="{face}" font-size="{size}" font-weight="{weight}">{text}</text>'
        )

    label(
        44,
        37,
        14,
        "KNOTRAIL ZERO     /     OTHELLO     /     OBSERVATION 672005",
        "teal",
        "monospace",
        700,
    )
    label(44, 86, 36, "Where repetition goes wrong", face="Georgia", weight=700)
    for x0, b, title in [
        (72, before, "After turn 32"),
        (544, after, "After turn 45 · Black plays G8"),
    ]:
        label(x0, 132, 21, title, weight=600)
        for j in range(8):
            label(x0 + 46 * j + 18, 162, 15, coord(j)[0])
            label(x0 - 21, 197 + 46 * j, 15, str(j + 1))
        for a in range(64):
            x = x0 + 46 * (a % 8)
            y = 170 + 46 * (a // 8)
            col = {54: "#ef946d", 47: "#46bfaa", 55: "#a4d7c9", 63: "#a4d7c9"}.get(
                a, "#e2e5da"
            )
            pieces.append(
                f'<rect x="{x}" y="{y}" width="44" height="44" rx="3" fill="{col}"/>'
            )
            if a in b:
                fill = "#18312e" if b[a] == 1 else "#fffefa"
                pieces.append(
                    f'<circle cx="{x + 22}" cy="{y + 22}" r="15" fill="{fill}" stroke="#18312e" stroke-width="1.3"/>'
                )
    label(72, 578, 17, "H8 supports H7, which supports H6.", "#007165", weight=600)
    label(544, 578, 17, "G7 also touches H7, but it flips.", "#a13914", weight=600)
    write(
        folder.parent / "counterexample.svg",
        ("\n".join([*pieces, "</svg>"]) + "\n").encode(),
    )


def trace():
    data = stream(672006)
    p = programs[2]
    series = list(steps(data, p))
    ix = int(np.flatnonzero((series[-1] & ~series[-2]).any(axis=1))[0])
    line = [
        x
        for x in gzip.decompress((folder / "random-672006.gz").read_bytes())
        .decode()
        .splitlines()
        if len(x) >= 96
    ][ix]
    layers = [(data[0][ix] != 0) & np.isin(np.arange(64), p["base"])] + [
        x[ix] for x in series
    ]
    additions = [
        [coord(i) for i in np.flatnonzero(row if not j else row & ~layers[j - 1])]
        for j, row in enumerate(layers)
    ]
    info = dict(
        seed=672006,
        program=p["seed"],
        index=ix,
        snapshot=line[:64],
        board=data[0][ix].reshape(8, 8).tolist(),
        additions=additions,
    )
    print(additions)
    write(folder / "trace.json", (json.dumps(info, indent=1) + "\n").encode())


if __name__ == "__main__":
    diagram()
    trace()
