"""Run only after every fit is frozen. Search is confined to the MCTS opponent."""

import io
import json
from pathlib import Path
import subprocess
import sys
import torch
from crossover import Player, challenge, cases
from structure_exam import FixedArena
from represent_exam import Policy, player as prior
from direct_exam import Direct
from represent2_control import setup
from represent_control import inputs
from represent2_freeze import neural
from represent_models import check
from represent2_depth import lab, root
from represent2_mine import exe
from represent2_history import historical
from privileged_data import save
from player import legal, position, result, play


def config():
    check(root / "players.sha256")
    check(root / "examination.sha256")
    torch.set_num_threads(1)
    setup()
    return json.loads((root / "roster.json").read_text())


class Diagnostic(Policy):
    def __init__(self, name, args):
        self.name = name
        self.n = self.micros = 0
        self.proc = subprocess.Popen(
            [exe, "play", *args],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )


class Mirrored(Policy):
    def __init__(self):
        super().__init__(neural)

    @torch.inference_mode()
    def choices(self, lines, ids):
        moves = []
        assert len(lines) == len(ids)
        for i in range(0, len(lines), 128):
            x = inputs(lines[i : i + 128])
            score = (self.net(x) + self.net(x.flip(-1)).flip(-1)) * 0.5
            score[x[:, 2].sum(1) == 0] = -torch.inf
            moves.extend(score.argmax(1).tolist())
        return moves


def agent(cfg, name):
    if name == "frozen-direct":
        p = Direct(Path("results/championship/direct.model"))
    elif name in cfg["spec"]:
        p = Diagnostic(name, cfg["spec"][name])
    elif name == "net-reflection":
        p = Mirrored()
    elif name == "ARENA":
        p = FixedArena()
    else:
        p = prior(name)
    p.name = name
    return p


def matches(cfg, against):
    openings = (root / "openings.txt").read_text().splitlines()
    assert len(openings) == 512
    a = FixedArena() if against == "arena" else Player("mcts", 100)
    output = []
    for name in cfg["matches"]:
        path = lab / f"games-{against}-{name}.txt"
        if not path.exists():
            out = io.StringIO()
            b = agent(cfg, name)
            challenge(a, b, openings, out)
            b.close()
            save(path, out.getvalue())
        output.append(path.read_text())
    a.close()
    save(root / f"games-{against}.txt", "".join(output))


def populations():
    def load(path):
        return [r.split() for r in path.read_text().splitlines()]

    held = load(Path("work/privileged/holdout.txt"))
    public = [
        (
            r["moves"],
            "".join(
                "X" if x == -1000 else "LDW"[int(x > 0) - int(x < 0) + 1]
                for x in r["scores"]
            ),
        )
        for r in cases()
    ]
    fresh = load(lab / "outcomes.txt")
    conflicts = historical()
    mirror = str.maketrans("0123456", "6543210")
    return dict(
        held=held,
        public=public,
        fresh=fresh,
        reverse=[(s.translate(mirror), v[::-1]) for s, v in fresh],
        conflict=conflicts,
    )


def positions(cfg):
    seq = [s for v in populations().values() for s, _ in v]
    output = []
    for name in cfg["panels"] + ["ARENA"]:
        b = agent(cfg, name)
        moves = b.choices(seq, range(len(seq)))
        b.close()
        assert len(seq) == len(moves)
        output.append(name + " " + "".join(map(str, moves)) + "\n")
        print("examined", name, len(seq), flush=True)
    save(root / "decisions.txt", "".join(output))


def proof_cases():
    roots = []
    for s, v in populations()["fresh"]:
        if len(s) < 26 or "W" not in v:
            continue
        state = position(s)
        if any(result(play(state, c)) == -1 for c in legal(state)):
            continue
        assert result(state) is None
        roots.append(s)
    return roots


def verify(b, roots):
    # A frontier is indexed by root and by transposition within that root.
    # Players are deterministic and stateless. A draw refutes a guaranteed win.
    flags = {}
    active = {s: {position(s): s} for s in roots}
    calls = {s: 0 for s in roots}
    while active:
        following = {}
        distinct = {}
        for level in active.values():
            for board, s in level.items():
                distinct.setdefault(board, s)
        seq = list(distinct.values())
        moves = b.choices(seq, range(len(seq)))
        choice = dict(zip(distinct, moves, strict=True))
        for base, level in active.items():
            successors = {}
            for state, line in level.items():
                calls[base] += 1
                c = choice[state]
                assert c in legal(state)
                own = play(state, c)
                next_line = line + str(c)
                if result(own) == -1:
                    continue
                if result(own) == 0:
                    flags[base] = next_line
                    break
                for reply in legal(own):
                    after = play(own, reply)
                    path = next_line + str(reply)
                    if result(after) is not None:
                        flags[base] = path
                        break
                    successors.setdefault(after, path)
                if base in flags:
                    break
            if base not in flags:
                if successors:
                    following[base] = successors
                else:
                    flags[base] = "-"
        active = following
    assert set(flags) == set(roots)
    return [(s, "W" if flags[s] == "-" else "F", calls[s], flags[s]) for s in roots]


def proofs(cfg):
    cases = proof_cases()
    print("roots", len(cases), flush=True)
    rows = []
    for name in cfg["panels"] + ["ARENA"]:
        file = lab / f"verify-{name}.txt"
        if not file.exists():
            b = agent(cfg, name)
            data = verify(b, cases)
            b.close()
            save(
                file,
                "".join(
                    f"{name} {s} {status} {n} {path}\n" for s, status, n, path in data
                ),
            )
            print(
                name,
                sum(s == "W" for _, s, _, _ in data),
                sum(n for _, _, n, _ in data),
                flush=True,
            )
        rows.append(file.read_text())
    save(root / "proofs.txt", "".join(rows))


if __name__ == "__main__":
    cfg = config()
    for arg in sys.argv[1:]:
        if arg in ("arena", "mcts"):
            matches(cfg, arg)
        elif arg == "positions":
            positions(cfg)
        elif arg == "proofs":
            proofs(cfg)
        else:
            raise ValueError(arg)
