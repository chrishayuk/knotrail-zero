"""Exploratory assessment on positions ARENA actually faced against the primary fit."""

from pathlib import Path
import subprocess
from privileged_data import key, label, lab, root, save, digest

primary = "exact-576-pool"


def transfers():
    seen = {key(s.split()[0]) for s in (lab / "fit.txt").read_text().splitlines()}
    actions = {}
    for line in (root / "matches.txt").read_text().splitlines():
        fields = line.split()
        if fields[2] != primary:
            continue
        for i, g in enumerate(fields[8:]):
            for t in range(6 + i % 2, len(g), 2):
                if key(g[:t]) not in seen:
                    assert actions.setdefault(g[:t], g[t]) == g[t]
    assert actions
    label("arena", actions)
    data = ["ARENA " + "".join(actions.values()) + "\n"]
    for line in (root / "diagnostics.sha256").read_text().splitlines():
        h, s = line.split()
        p = Path(s)
        assert digest(p) == h
        if p.stem not in {
            primary,
            "direct",
            "visits-576-pool",
            "search-576-pool",
            "mass-576-pool",
        }:
            continue
        result = subprocess.run(
            ["target/release/examples/challenge", p, "0", "0"],
            input="".join(f"{i + 1} {s}\n" for i, s in enumerate(actions)),
            text=True,
            capture_output=True,
            check=True,
        )
        moves = "".join(r.split()[0] for r in result.stdout.splitlines())
        assert len(moves) == len(actions)
        data.append(p.stem + " " + moves + "\n")
    save(root / "arena-actions.txt", "".join(data))
    save(root / "arena.sha256", f"{digest(lab / 'arena.txt')}  {lab}/arena.txt\n")


if __name__ == "__main__":
    transfers()
