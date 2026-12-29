"""Collision witnesses and integer fits on the exact leaf vectors, single orientation."""

import subprocess
from represent2_scores import table
from represent2_fit import moves
from represent2_depth import lab, root
from represent2_mine import exe
from privileged_data import save
from represent2_scale import limits


def run():
    conflicts = []
    for line in open("results/structure/conflict-labels.txt"):
        s, values = line.split()
        if len(set(values) - {"X"}) < 2:
            continue
        best = max(values, key="XLDW".index)
        mask = "".join("X" if c == "X" else str(int(c == best)) for c in values)
        conflicts.append(f"0 {s} {mask}\n")
    save(lab / "conflicts.txt", "".join(conflicts))
    rows = []
    witnesses = ""
    for panel in ["conflicts", *limits]:
        base = ["raw", "spread"]
        if panel in (1024, "conflicts"):
            base += ["pool", "contest", "center", "abs"]
        if panel != "conflicts":
            base += ["permuted"]
        for family in base:
            model = (
                family
                if panel in (1024, "conflicts") and family != "permuted"
                else f"{family}-{panel}"
            )
            file = lab / (model + ".diag")
            data = lab / (
                "conflicts.txt"
                if panel == "conflicts"
                else ("random" if family == "permuted" else "true") + f"-{panel}.txt"
            )
            examples = [line.split()[1:] for line in data.read_text().splitlines()]
            n = len(examples)
            fitted = moves([exe, "play", str(file), "single"], examples)
            shared = moves([exe, "play", str(file), "share"], examples)
            epochs = 512 if n < 3000 else (128 if n < 15000 else 32)
            result = subprocess.run(
                [exe, "capacity", str(file), str(data), str(epochs)],
                text=True,
                capture_output=True,
                check=True,
            )
            *why, values = result.stdout.splitlines()
            values = list(map(int, values.split(",")))
            assert values[0] == n and fitted <= values[6], (model, fitted, values)
            print(panel, model, n, fitted, shared, values[6:8], flush=True)
            rows.append([panel, model, *values, epochs, fitted, shared])
            witnesses += "".join(f"{panel} {model} {s}\n" for s in why)
    table(
        "capacity",
        "panel model boards actions signatures impossible pairs disjoint upper integer strict epoch limit fitted reflected_fit",
        rows,
    )
    save(root / "conflicts.txt", witnesses)


if __name__ == "__main__":
    run()
