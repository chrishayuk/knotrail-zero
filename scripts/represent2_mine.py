"""Supply one raw board per game to a learner with no label or game-result input."""

from pathlib import Path
import subprocess
from privileged_data import split, save, lab as prior
from represent_models import check
from represent2_depth import lab, root

exe = "target/release/examples/relations"


def samples():
    check(Path("results/represent/examples.sha256"))
    seq = (lab / "examples.txt").read_text().splitlines()
    train, _ = split()
    data = {}
    k = 0
    labels = dict(row.split() for row in (prior / "fit.txt").read_text().splitlines())
    for seed, _, line in train:
        game, s, *_ = line.split()
        if len(set(labels[s]) - {"X"}) < 2:
            continue
        assert seq[k].split()[:2] == [game, s]
        k += 2
        key = (seed, int(game))
        if key in data:
            assert s.startswith(data[key])
        data[key] = s
    assert k == len(seq) == 71382
    return data


def run(name, lines, shuffle=False):
    print(name, len(lines), flush=True)
    result = subprocess.run(
        [exe, "mine", "shuffle" if shuffle else "real"],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    save(root / f"mine-{name}.csv", result.stdout)


if __name__ == "__main__":
    d = samples()
    run("full", list(d.values()))
    for limit in (8, 32, 128, 512):
        run(str(limit), [s for (_, i), s in d.items() if i < limit])
    for history in sorted({h for h, _ in d}):
        run(str(history), [s for (h, _), s in d.items() if history == h])
    run("shuffle", list(d.values()), True)
