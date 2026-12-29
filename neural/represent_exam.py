"""Hash-locked assessment of diagnostic players. Always direct, in both colours."""

import io
from pathlib import Path
import subprocess
import sys
import torch
from crossover import challenge, cases
from direct_exam import Direct
from structure_exam import FixedArena
from represent_control import inputs, load
from privileged_data import save, key, label, digest
from represent_models import command, check, prior, entrants, panels, primary, root

old = Path("work/privileged")


class Policy:
    def __init__(self, name):
        self.name = name
        self.n = self.micros = 0
        if name.startswith("net-"):
            self.net = load(int(name.split("-")[1]))
        else:
            self.proc = subprocess.Popen(
                command(name), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
            )

    @torch.inference_mode()
    def choices(self, lines, ids):
        assert len(lines) == len(ids)
        ans = []
        for start in range(0, len(lines), 256):
            batch = lines[start : start + 256]
            if hasattr(self, "net"):
                x = inputs(batch)
                scores = self.net(x)
                assert torch.isfinite(scores).all()
                scores[x[:, 2].sum(1) == 0] = -torch.inf
                ans.extend(scores.argmax(1).tolist())
            else:
                self.proc.stdin.write("\n".join(batch) + "\n")
                self.proc.stdin.flush()
                ans.extend(int(self.proc.stdout.readline()) for _ in batch)
        return ans

    def close(self):
        if hasattr(self, "proc"):
            self.proc.stdin.close()
            assert self.proc.wait() == 0


def player(name):
    if name in prior:
        return Direct(old / (name + ".diagnostic"))
    return Policy(name)


def play():
    starts = (root / "openings.txt").read_text().splitlines()
    assert len(starts) == len(set(map(key, starts))) == 512
    arena = FixedArena()
    out = io.StringIO()
    for name in entrants:
        challenge(arena, player(name), starts, out)
    save(root / "matches.txt", out.getvalue())
    print("Distinct ARENA prefixes", len(arena.played), flush=True)


def assess(name, seq, models):
    rows = []
    for m in models:
        p = player(m)
        moves = p.choices(seq, range(len(seq)))
        p.close()
        assert len(moves) == len(seq)
        rows.append(m + " " + "".join(map(str, moves)) + "\n")
    save(root / name, "".join(rows))


def positions():
    seq = [
        r.split()[0]
        for f in ["fit", "holdout"]
        for r in (old / (f + ".txt")).read_text().splitlines()
    ]
    seq.extend(r["moves"] for r in cases())
    assess("decisions.txt", seq, panels)


def opponent():
    seen = {key(r.split()[0]) for r in (old / "fit.txt").read_text().splitlines()}
    actions = {}
    for row in (root / "matches.txt").read_text().splitlines():
        f = row.split()
        if f[2] != primary:
            continue
        for i, s in enumerate(f[8:]):
            for j in range(6 + i % 2, len(s), 2):
                if key(s[:j]) not in seen:
                    assert actions.setdefault(s[:j], s[j]) == s[j]
    assert len(actions) > 0
    # Pons is called only on these frozen test prefixes after match play.
    label("represent-arena", list(actions))
    p = old / "represent-arena.txt"
    save(root / "arena.sha256", f"{digest(p)}  {p}\n")
    save(root / "opponent.txt", "".join(actions.values()) + "\n")
    assess("arena-actions.txt", list(actions), entrants)


if __name__ == "__main__":
    for f in ("tables", "players", "examples"):
        check(root / (f + ".sha256"))
    check(Path("results/privileged/diagnostics.sha256"))
    {"matches": play, "positions": positions, "opponent": opponent}[sys.argv[1]]()
