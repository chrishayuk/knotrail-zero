"""Replace one accepted node with its archived runner-up. Keep all later edits."""

from facts import rules, raw, invoke
from check_facts import out, lab, reference, count
from common_acq import table
from games import replay
from pathlib import Path
import numpy as np
import gzip
import json
import tempfile


def load(name):
    rows = json.loads(gzip.decompress((out / f"{name}.gz").read_bytes()))
    boards = []
    for path, *_ in rows:
        b, _ = replay(8, [m if m != 64 else -1 for m in bytes.fromhex(path)])
        boards.append(tuple(sum(1 << m for m in b if b[m] == s) for s in (1, -1)))
    return boards, np.array([r[1] for r in rows], dtype=np.uint64)


def test(k, boards, truth):
    name = f"persist-{k}-chain"
    text = (out / (name + ".txt")).read_text()
    original = rules(text)
    reviewed = rules((out / f"review-{k}-chain.txt").read_text())
    differences = [
        i
        for i, (x, y) in enumerate(zip(original, reviewed, strict=True))
        if x[:3] != y[:3]
    ]
    if not differences:
        return
    (idx,) = differences
    node = idx + 300
    (choice,) = [
        r.split()[2]
        for r in text.splitlines()
        if r.startswith(f"trial {node} ")
        and list(map(int, r.split()[3:6])) == list(reviewed[idx][:3])
    ]
    with tempfile.TemporaryDirectory(dir=lab) as temp:
        d = Path(temp)
        db = d / "graph.sqlite"
        db.write_bytes(gzip.decompress((out / (name + ".sqlite.gz")).read_bytes()))
        pins = invoke("facts-revise", db, node, choice).split()
        assert len(set(pins)) == 4 and pins[0] == text.splitlines()[-1].split()[-1]
        (d / "inputs").write_bytes(raw(boards))
        invoke("facts-read", db, d / "inputs", d / "pred")
        old, new, undo = np.fromfile(d / "pred", dtype="<u8").reshape(3, -1)
        assert np.array_equal(old, undo)
        assert np.array_equal(old, reference(boards, original)[-1])
        assert np.array_equal(new, reference(boards, reviewed)[-1])
        yield [
            k,
            node,
            choice,
            len(boards),
            count(old & ~new & truth).sum(),
            count(new & ~old & truth).sum(),
            count(old & ~new & ~truth).sum(),
            count(new & ~old & ~truth).sum(),
            int((old != undo).sum()),
            *pins,
        ]


if __name__ == "__main__":
    a, x = load("challenge-0")
    b, y = load("challenge-1")
    table(
        "restore.csv",
        "fit node branch boards correct_lost correct_added errors_removed errors_added undo_disagreements original trial amended restored",
        [r for k in range(3) for r in test(k, a + b, np.r_[x, y])],
    )
