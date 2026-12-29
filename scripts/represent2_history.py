"""Align exactly with the 309 earlier pairs. Exclude the three-cycle appendix."""

from pathlib import Path
import subprocess
from privileged_data import save, key
from represent2_depth import lab, root
from represent2_scores import table
from represent2_fit import moves
from represent2_mine import exe


def historical():
    base = Path("results/structure")
    heads = [
        s
        for line in (base / "theory.txt").read_text().splitlines()
        for s in line.split()[1:3]
    ]
    labels = [
        line.split() for line in (base / "conflict-labels.txt").read_text().splitlines()
    ]
    assert (
        len(heads) == 618
        and [x for x, _ in labels[:618]] == heads
        and len(labels) == 621
    )
    return labels[:618]


def audit():
    seen = {
        key(line.split()[1]) for line in (lab / "examples.txt").read_text().splitlines()
    }
    cases = []
    for s, v in historical():
        if len(set(v) - {"X"}) > 1:
            best = max(v, key="XLDW".index)
            cases.append(
                (s, "".join("X" if c == "X" else str(int(c == best)) for c in v))
            )
    assert len(cases) == 274
    source = lab / "prior-pairs.txt"
    save(source, "".join(f"0 {s} {v}\n" for s, v in cases))
    table_rows = []
    why = ""
    for name in [
        "raw",
        "spread",
        "pool",
        "center",
        "contest",
        "abs",
        "six-256",
        "tree-mixed",
        "mixed",
    ]:
        path = str(lab / (name + ".diag"))
        p = subprocess.run(
            [exe, "capacity", path, str(source), "512"],
            text=True,
            capture_output=True,
            check=True,
        )
        *witnesses, values = p.stdout.splitlines()
        why += "".join(f"{name} {r}\n" for r in witnesses)
        row = list(map(int, values.split(",")))
        alt = moves([exe, "play", path, "single"], cases)
        assert alt <= row[6]
        table_rows.append([name, sum(key(s) in seen for s, _ in cases), *row, alt])
    table(
        "prior-pairs",
        "model in_fit boards actions signatures impossible pairs disjoint upper integer strict epoch fitted",
        table_rows,
    )
    save(root / "prior-witnesses.txt", why)


if __name__ == "__main__":
    audit()
