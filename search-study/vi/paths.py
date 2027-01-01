"""Check every actual primary player decision on each fresh UCT panel.

Regenerate the graph, remove the discovery edge on a private copy or restore
it, advance twice, and send only inference inputs through CURRENT. No move
targets or assessment outcomes are supplied. The historical base adapter
expects a visits field in the transport text and ignores it. We supply zero.
"""

from data import put, read, pack, sha
from follow import path, dst, lab, payload
from examine import batch, state
from run import prepare, tool, parse
from replay import board
from panel import apply, options
import tempfile
import sys
import numpy as np
from pathlib import Path
import time
import resource


def positions(k, m):
    bases = [board(r) for r in read(dst / f"o-{k}.gz")]
    games = read(dst / f"games-{k}.gz")
    j = games["names"].index(m + ".2")
    rows = []
    mandatory = passes = 0
    for i, paths in enumerate(games["rows"]):
        b = list(bases[i // 2][0])
        for t, a in enumerate(bytes.fromhex(paths[j])):
            c = "BW"[t % 2]
            if t % 2 == i % 2:
                moves = options(b, c)
                if len(moves) < 2:
                    mandatory += 1
                    passes += int(not moves)
                    assert a == (moves[0] if moves else 64)
                else:
                    x, y = state(b, c)
                    rows.append((x, y, moves, a))
            apply(b, c, a)
    return rows, mandatory, passes


def replay(k, m):
    inputs, mandatory, passes = positions(k, m)
    branch = "vi-cut" if m == "A" else "vi-retain"
    goals = read(path(k, m))
    with tempfile.TemporaryDirectory(dir=lab) as folder:
        root = Path(folder)
        first, _ = prepare(root, payload(k, "P")[0], "P")
        assert first["digest"] == goals[0]["digest"]
        tool(root, branch, "state")
        text, _ = tool(root, "vi-step", "state", 2)
        saved = parse(text)[-1]
        assert (
            saved["terms"] == goals[2]["terms"]
            and saved["digest"] == goals[2]["digest"]
        )
        raw = []
        for x, y, moves, a in inputs:
            raw.append(
                f"0 0 {x} {y} ".encode()
                + b" ".join(f"{move} 0".encode() for move in moves)
            )
        # Chunk the probe to avoid placing large arrays in the evaluator.
        native = []
        total = 0
        for start in range(0, len(raw), 512):
            subset = inputs[start : start + 512]
            (root / "obs").write_bytes(pack(k + 1, raw[start : start + 512]))
            tool(root, "vi-check", "state", "obs", "scores")
            data = (root / "scores").read_bytes()
            compiled, _ = batch(
                k, {m: saved["terms"]}, "scores", [(x, y) for x, y, _, _ in subset]
            )
            vals = [list(map(int, r.split())) for r in compiled]
            buf = (
                np.array([v for row in vals for v in row[1:]], dtype="<i4").tobytes()
                + np.array([r[0] for r in vals], dtype="<u8").tobytes()
            )
            assert buf == data
            native.append(data)
            for r, (_, _, legal, a) in zip(vals, subset, strict=True):
                assert len(r) == 1 + len(legal)
                assert a == legal[r[1:].index(max(r[1:]))]
                total += len(legal)
        return dict(
            decisions=len(inputs),
            forced=mandatory,
            passes=passes,
            scores=total,
            digest=sha(b"".join(native)),
            revision=saved["pin"],
        )


def clock():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + c.ru_utime + c.ru_stime


if __name__ == "__main__":
    for k in range(36):
        if str(k) not in sys.argv and "all" not in sys.argv:
            continue
        f = lab / f"parity-{k}.json"
        if not f.exists():
            t = clock()
            stats = {m: replay(k, m) for m in ("A", "P")}
            put(f, stats)
            put(lab / f"check-time-{k}.json", round(clock() - t, 6))
        print("checked", k, flush=True)
    if "all" in sys.argv:
        put(dst / "parity.json.gz", [read(lab / f"parity-{k}.json") for k in range(36)])
