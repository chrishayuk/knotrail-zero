"""Development-only comparisons. No public benchmark labels or matches."""

from subprocess import run
from io import StringIO
import csv
import statistics
import numpy as np
from privileged_data import lab as old, save
from represent_structure import dtype, pack, counts
from represent2_depth import root, lab, caps, exe


def table(name, header, rows):
    out = StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(root / (name + ".csv"), out.getvalue())


def development():
    result = []
    for line in (old / "holdout.txt").read_text().splitlines():
        s, v = line.split()
        if len(set(v) - {"X"}) > 1:
            m = max(v, key="XLDW".index)
            result.append(
                (s, "".join("X" if c == "X" else str(int(c == m)) for c in v))
            )
    assert len(result) == 3581
    return result


def depth():
    panel = development()
    data = "".join(s + "\n" for s, _ in panel)
    records = []
    for cap in caps:
        path = lab / f"depth{cap}"
        t = np.fromfile(path / "recursive-1024.tables", dtype)
        z = [0] * 286
        for row in t:
            z.append(1 + max(z[j] for j in row["refs"]))
        assert max(z) <= cap
        links = counts(t)
        for mode in ["original", "refit", "256"]:
            args = ["recursive", "1024", "256", mode]

            def get(stage):
                return run(
                    [str(exe.resolve()), stage, *args],
                    cwd=lab / f"exec{cap}",
                    input=data,
                    text=True,
                    capture_output=True,
                    check=True,
                ).stdout

            d = lab / f"exec{cap}" / lab
            d.parent.mkdir(parents=True, exist_ok=True)
            if not d.exists():
                d.symlink_to(path.resolve(), target_is_directory=True)
            predicted = list(map(int, get("play").split()))
            ok = sum(
                mask[a] == "1" for (_, mask), a in zip(panel, predicted, strict=True)
            )
            n, right, _, strict, both = map(int, get("capacity").split(","))
            timing = statistics.median(map(float, get("cost").split()))
            print(
                cap,
                mode,
                round(100 * right / n, 2),
                round(100 * ok / len(panel), 2),
                round(timing, 2),
                flush=True,
            )
            records.append(
                [
                    cap,
                    mode,
                    max(z),
                    sum(links.values()),
                    len(links),
                    sum(c > 1 for c in links.values()),
                    len(pack(t)),
                    n,
                    right,
                    strict,
                    both,
                    len(panel),
                    ok,
                    round(100 * ok / len(panel), 4),
                ]
            )
    table(
        "depth",
        "cap mode depth links sources reused packed_greedy train correct strict both dev optimal dev_pct",
        records,
    )


if __name__ == "__main__":
    depth()
