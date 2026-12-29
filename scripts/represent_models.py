"""Diagnostic identities. All fitted files stay in scratch space."""

from pathlib import Path
import subprocess
from privileged_data import save, digest
from represent_structure import hub, rows, arms, sizes
from represent_data import root, lab


nets = (306011, 306012, 306013)
primary = "recursive"
baseline = "whole"
prior = ["exact-576-pool", "visits-576-pool"]
entrants = [*prior, *arms, "short", *[f"net-{s}" for s in nets]]
curves = [f"{arm}-{size}" for arm in ("whole", "recursive") for size in sizes[:-1]]
interventions = ["cut-all", "cut-hub", "refit-whole", "refit-recursive"]
panels = entrants + curves + interventions


def command(name, mode="play"):
    arm = name
    n = 1024
    count = 256
    change = "original"
    if name == "short":
        arm = "recursive"
        count = 64
    elif name in curves:
        arm, n = name.split("-")
    elif name.startswith("cut-"):
        arm = "recursive"
        change = "256" if name == "cut-all" else str(hub(rows("recursive", 1024)))
    elif name.startswith("refit-"):
        arm = name[6:]
        change = "refit"
    assert arm in arms
    return ["target/release/examples/represent", mode, arm, str(n), str(count), change]


def lookup(name, lines):
    p = subprocess.run(
        command(name),
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    moves = p.stdout.splitlines()
    assert len(moves) == len(lines)
    return "".join(moves)


def check(file):
    for line in file.read_text().splitlines():
        h, s = line.split()
        assert digest(Path(s)) == h, s


def freeze():
    check(root / "examples.sha256")
    check(root / "tables.sha256")
    paths = [root / "openings.txt", root / "examples.sha256", root / "tables.sha256"]
    paths.extend(lab / f"net-{s}.npz" for s in nets)
    paths.extend(lab / f"{arm}.refit" for arm in ("whole", "recursive"))
    for name in prior:
        p = Path("work/privileged") / (name + ".diagnostic")
        assert (
            f"{digest(p)}  {p}"
            in Path("results/privileged/diagnostics.sha256").read_text().splitlines()
        )
        paths.append(p)
    save(root / "players.sha256", "".join(f"{digest(p)}  {p}\n" for p in paths))
    logs = "seed,epoch,mean_online_loss\n"
    for s in nets:
        lines = (lab / f"net-{s}.log").read_text().splitlines()
        assert len(lines) == 24
        for i, line in enumerate(lines):
            a, b, loss, cpu = line.split()
            assert (int(a), int(b)) == (s, i + 1) and float(cpu) > 0
            logs += f"{a},{b},{loss}\n"
    save(root / "neural-loss.csv", logs)
    loss = "arm,sweep,hinge,regularised\n"
    for arm in ("whole", "recursive"):
        loss += (lab / f"{arm}-loss.csv").read_text()
    save(root / "refit.csv", loss)


if __name__ == "__main__":
    freeze()
