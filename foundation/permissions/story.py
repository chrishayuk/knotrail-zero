"""Reconstruct the same two actual corrections from independent Python board rules."""

from generate import load, out, models
from world import replay, moves, outcome
from foundation.permissions.verify import live
from pathlib import Path
import json
import sys


def frames():
    root, pairs = load(out / "panel2.gz")[2]
    seq = pairs[4][0]
    assert [r[1] for r in seq] == [-1, 1, -1]
    programs, _ = models()
    traces = []
    for cap, (line, z, *_) in enumerate(seq):
        if "--live" in sys.argv:
            live([root, pairs], [4, cap], programs[4], 0)
        trace = []
        p = bytes.fromhex(line)
        for k in range(26, len(p) + 1):
            b = replay("o", p[:k])
            if k % 2:
                b = b.translate(str.maketrans("BW", "WB"))
            trace.append([b, p[k] if k < len(p) else None])
        assert not moves("o", replay("o", p))
        assert outcome("o", trace[-1][0]) == z
        print(cap, len(p), trace[-1][0].count("B"), trace[-1][0].count("W"))
        traces.append(trace)
    return traces


if __name__ == "__main__":
    d = Path(__file__).parent
    text = (
        (d / "story.template")
        .read_text()
        .replace("DATAHERE", json.dumps(frames(), separators=(",", ":")))
    )
    (d / "Twice.html").write_text(text)
