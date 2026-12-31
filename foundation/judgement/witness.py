"""Replay the first sign reversal, forcing only the first grant and keeping one source."""

from judge_data import g, out, source
from foundation.judgement.verify import independent
from verify_control import live, programs
from world import replay
import sys


def run(online):
    case = g.load(out / "hindsight.json")["replica"]["example"][0]
    root, pairs = g.load(out / "test0.gz")[case["opening"]]
    seq = pairs[case["source"]][case["seat"]]
    ply = seq[0][2]
    if online:
        entries = programs()[case["source"]]
    lines = {}
    for h in [None] + case["histories"]:
        j = independent(seq, h) if h is not None else 0
        path, z = seq[j][:2]
        if online:
            table = [] if h is None else [dict(decision=[1] * 16)] + source(h)[0]
            assert live(root, case["seat"], entries, table, 8) == (path, z, j)
        if h is not None:
            assert (z - case["base"]) / 2 == case["values"][case["histories"].index(h)]
        tape = bytes.fromhex(path)
        frames = []
        for t in range(ply, len(tape) + 1):
            b = replay("o", tape[:t])
            if t % 2:
                b = b.translate(str.maketrans("BW", "WB"))
            frames.append(b)
        assert (frames[-1].count("B") - frames[-1].count("W")) * z >= 0
        lines[str(h)] = dict(frames=frames, moves=list(tape[ply:]), result=z, uses=j)
    assert len({r["frames"][0] for r in lines.values()}) == 1
    assert len({row["moves"][0] for k, row in lines.items() if k != "None"}) == 1
    g.write(out / "witness.gz", dict(case=case, root=root, ply=ply, lines=lines))
    print(
        [
            (
                h,
                lines[h]["uses"],
                lines[h]["frames"][-1].count("B"),
                lines[h]["frames"][-1].count("W"),
            )
            for h in ["None", "6", "23"]
        ]
    )


if __name__ == "__main__":
    run("--offline" not in sys.argv)
