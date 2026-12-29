"""New game families. Separate collection of board identities and later labelling."""

import runpy
import random
import sys
from pathlib import Path
import subprocess
from privileged_data import save, digest, split, public, key, solve
from represent2_depth import root, lab

referee = runpy.run_path("scripts/cup-audit.py")


def collect():
    path = lab / "trajectories.txt"
    p = subprocess.run(
        ["target/release/examples/relations_panel"],
        capture_output=True,
        text=True,
        check=True,
    )
    save(path, p.stdout)
    games = {}
    starts = (root / "openings.txt").read_text().splitlines()
    for line in p.stdout.splitlines():
        f, k, s = line.split()
        assert s[:6] == starts[int(k)]
        referee["winner"](s)
        games[int(k), int(f)] = s
    assert len(games) == 1536
    fit, held = split()
    seen = {key(r.split()[1]) for _, _, r in fit}
    seen.update(map(key, held))
    seen.update(map(key, public()))
    for seed in (301001, 301002, 301003):
        seen.update(
            key(r.split()[1])
            for r in Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines()
        )
    rows = []
    for j, s in enumerate(starts):
        assert key(s) not in seen
        rows.append(f"{j} root {s}\n")
        seen.add(key(s))
    rng = random.Random(307041)
    groups = list(games)
    rng.shuffle(groups)
    for j, f in groups:
        s = games[j, f]
        for start, end, cap in [(7, 12, 2), (12, 20, 2), (20, 26, 2), (26, 42, 6)]:
            choices = [
                s[:i] for i in range(start, min(end, len(s))) if key(s[:i]) not in seen
            ]
            for v in rng.sample(choices, min(cap, len(choices))):
                assert key(v) not in seen
                seen.add(key(v))
                rows.append(f"{j} {['random', 'rollout', 'guided'][f]} {v}\n")
    save(lab / "fresh.txt", "".join(rows))
    save(
        root / "examination.sha256",
        "".join(f"{digest(p)}  {p}\n" for p in [path, lab / "fresh.txt"]),
    )
    print("fixed", len(rows), "position identities")


def label():
    from represent_models import check

    check(root / "players.sha256")
    check(root / "examination.sha256")
    seq = [r.split()[2] for r in (lab / "fresh.txt").read_text().splitlines()]
    outputs = []
    for i in range(0, len(seq), 256):
        batch = seq[i : i + 256]
        path = lab / f"solved-{i}.txt"
        if not path.exists():
            save(path, solve(batch))
        data = path.read_text()
        assert [r.split()[0] for r in data.splitlines()] == batch
        outputs.append(data)
        print(i, len(seq), flush=True)
    save(lab / "outcomes.txt", "".join(outputs))
    values = dict(r.split() for r in "".join(outputs).splitlines())
    assert len(values) == len(seq)
    verified = 0
    for s, v in values.items():
        if s[:-1] in values:
            assert (
                values[s[:-1]][int(s[-1])]
                == "WDL"[max("LDW".index(c) for c in v if c != "X")]
            )
            verified += 1
    print("checked", verified, "connected positions")


if __name__ == "__main__":
    {"collect": collect, "label": label}[sys.argv[1]]()
