"""Recheck the native import of the frozen PERSIST program on the same boards."""

from shared_v import work, table, graph, res
from coverage_v import grouped, bit
from parity import reference
from train import call, section
import tempfile
from pathlib import Path
import numpy as np
import csv


def audit():
    controls = {
        (r["panel"], r["method"]): r
        for r in csv.DictReader((res / "coverage.csv").open())
    }
    out = []
    for name, panel in grouped():
        xy = [
            tuple(bit(i for i, x in b.items() if x == s) for s in (1, -1))
            for b, _, _ in panel
        ]
        a, b = np.array(xy, "<u8").T
        n = len(a)
        # Ignore the move scores. One placeholder per board keeps passes in the test.
        data = b"".join(
            map(
                section,
                [
                    a.tobytes(),
                    b.tobytes(),
                    bytes(n),
                    b"\1" * n,
                    bytes(4 * n),
                    bytes(4 * n),
                ],
            )
        )
        with tempfile.TemporaryDirectory(dir=work) as d:
            f = Path(d) / "features"
            dst = Path(d) / "result"
            f.write_bytes(data)
            call("use-test", work / "learning-0.sqlite", "witness", f, dst, "full")
            original, repeat, old = (
                np.frombuffer(dst.read_bytes()[4 * n :], "<u8").reshape(3, n).tolist()
            )
        assert original == graph(xy)[-1].tolist() and old == list(reference(xy))
        truth = [t for _, t, _ in panel]
        for title, z in [("graph", original), ("repeat", repeat), ("witness2", old)]:
            correct = sum((v & t).bit_count() for v, t in zip(z, truth))
            err = sum((v & ~t).bit_count() for v, t in zip(z, truth))
            if title != "repeat":
                assert [correct, err] == [
                    int(controls[name, title][c]) for c in ("correct", "refuted")
                ]
            out.append(
                [
                    name,
                    title,
                    n,
                    sum(t.bit_count() for t in truth),
                    correct,
                    err,
                    sum((m & ~v).bit_count() for m, v in zip(original, z)),
                    sum((v & ~m).bit_count() for m, v in zip(original, z)),
                ]
            )
        print(name, out[-1], flush=True)
    table(
        "transport.csv",
        "sample program boards permanent correct errors removed added",
        out,
    )


if __name__ == "__main__":
    audit()
