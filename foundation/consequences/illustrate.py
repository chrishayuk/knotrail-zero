"""Two counterexamples and one independent parallel, entirely from replay data."""

from reconstruct import board, replay, step, square, read
from pathlib import Path
import json


def case(j, h, i, reply, comment):
    d = read(f"exam{j}.gz")
    path = bytes(d["paths"][i])
    fits = read("programs.gz")
    suffix = [fits[f"{h}-future{k}"]["model"] for k in [1, 2]]
    rows = []
    for k in range(2):
        for change in (False, True):
            w, t, loss = replay(d, i, k, suffix if change else [])
            a = t[""][1]
            turns = a + " " + reply
            who, m = t[turns]
            b = board(path)
            boards = [b]
            for turn, value in zip("BWB", [a, reply, m]):
                b = step(b, turn, next(q for q in range(64) if square(q) == value))
                boards.append(b)
            rows.append(
                dict(win=w, loss=loss, moves=[a, reply, m], who=who, boards=boards)
            )
    choices = [
        "AB"[d["plans"][f"{h}-{method}"]["initial"][i]]
        for method in ("fixed", "future")
    ]
    return dict(
        index=i, panel=j, history=h, rows=rows, choices=choices, comment=comment
    )


def examples():
    return [
        case(
            0,
            0,
            102,
            "H3",
            "Black starts with A1 under both policies. Watch which policy answers H3.",
        ),
        case(
            1,
            4,
            15,
            "H3",
            "Both start on A5. Does the same reversal appear in another history?",
        ),
        case(
            0,
            4,
            374,
            "H3",
            "Each source wins alone. Can either survive the later switches?",
        ),
    ]


if __name__ == "__main__":
    root = Path(__file__).parent
    template = (root / "viewer.html.in").read_text()
    (root / "Mind.html").write_text(
        template.replace("__CASES__", json.dumps(examples(), separators=(",", ":")))
    )
