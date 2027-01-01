"""One command for each published claim. Standard library, Cargo and a network for the first build.

python3 scripts/reproduce.py discovery    random games in, three shapes out
python3 scripts/reproduce.py failure      Connect Seven, which it cannot find
python3 scripts/reproduce.py guarantees   61 positions the earlier player failed to win and the new one always wins
python3 scripts/reproduce.py tactic       the tactic as a Knotrail graph, taken apart, and compared with Zero III
python3 scripts/reproduce.py records      recount both championships and audit the discovery study
python3 scripts/reproduce.py all
"""

import csv
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

os.chdir(Path(__file__).resolve().parent.parent)
sys.path.insert(0, "scripts")
from discover import expand, games, generate, root, seeds, winning  # noqa: E402

SIZE = 512
#: The revision that both championships were published from.
PUBLISHED = "2642d958336c3bd40ea668fdaf5c51cf223e771a"
nobody = (lambda s: s, frozenset())


def sh(*args, lines=None):
    text = None if lines is None else "".join(f"{s}\n" for s in lines)
    done = subprocess.run(
        [str(a) for a in args], text=True, input=text, stdout=subprocess.PIPE
    )
    if done.returncode:
        sys.exit(f"failed: {' '.join(map(str, args))}")
    return done.stdout.splitlines()


def draw(mask):
    cells = [(i % 8, i // 8) for i in range(64) if mask >> i & 1]
    for y in reversed(range(max(y for _, y in cells) + 1)):
        print(
            "      "
            + " ".join(
                "o" if (x, y) in cells else "."
                for x in range(max(x for x, _ in cells) + 1)
            )
        )
    print()


def mine(chosen):
    """The environment knows the rules. The miner gets two anonymous bit masks for each game and nothing else."""
    sh("cargo", "build", "--release", "--locked", "--example", "discover")
    recorded = {
        (r["game"], r["seed"], r["n"]): r
        for r in csv.DictReader((root / "geometry.csv").open())
    }
    for game in chosen:
        w, h, k, gravity = game
        name = f"{w}x{h}-k{k}-" + ("gravity" if gravity else "free")
        for seed in seeds:
            boards = generate(game, seed, SIZE, nobody)
            out = sh(
                "target/release/examples/discover",
                w,
                h,
                lines=[f"{a:x} {b:x}" for _, a, b in boards],
            )
            _, total, absent = out[-1].split()
            masks = sorted(int(s.split()[0], 16) for s in out[:-1])
            exact = expand(w, h, masks) == winning(w, h, k)
            row = recorded[name, str(seed), str(SIZE)]
            print(
                f"{name}, seed {seed}: {int(total):,} candidates, {int(absent):,} never seen complete, {len(masks)} kept. "
                + (
                    "Every winning line, and nothing else."
                    if exact
                    else "NOT the winning lines."
                )
            )
            if (
                exact != (row["exact"] == "1")
                or "/".join(f"{m:x}" for m in masks) != row["masks"]
            ):
                sys.exit("This differs from results/discover/geometry.csv")
            # The study left out openings kept for later tests in the standard game, so only its count of absences can differ.
            if game != games[0] and absent != row["absent"]:
                sys.exit(
                    "The count of absences differs from results/discover/geometry.csv"
                )
        for m in masks:
            draw(m)


def discovery():
    mine([g for g in games if g[2] != 7])


def failure():
    print(
        "Seven in a row is wider than the two to six cells that the miner can describe."
    )
    mine([g for g in games if g[2] == 7])


def play(role, boards):
    exe = "championship2/target/release/zero-iii"
    return [s.split()[0] for s in sh(exe, role, lines=boards)]


def guarantees():
    from discover_witness import board, wins

    sh(
        "cargo",
        "build",
        "--release",
        "--locked",
        "--manifest-path",
        "championship2/Cargo.toml",
    )
    rows = list(csv.DictReader((root / "counterfactual.csv").open()))
    lost = {r["root"]: r["old_reply"] for r in rows if r["old"] == "F"}
    lost.update(
        {
            r["root"]: r["path"]
            for r in csv.DictReader((root / "refutations.csv").open())
            if r["path"] != "-"
        }
    )
    roots = [r["root"] for r in rows if r["new"] == "W" and r["root"] in lost]
    # The earlier player, move by move, against the recorded defence.
    asked, said, drawn = [], [], 0
    for s in roots:
        t = s + lost[s]
        for i in range(len(s), len(t), 2):
            asked.append(t[:i])
            said.append(t[i])
        # It has the move at the root, so the player to move there is the one that should have won.
        if not any(wins(side) for side in board(t)[:2]):
            assert len(t) == 42
            drawn += 1
        else:
            assert (len(t) - 1) % 2 != len(s) % 2
    assert play("filter", asked) == said
    print(
        f"The earlier player lost {len(roots) - drawn} of {len(roots)} positions and drew {drawn}, on {len(asked)} moves that it chose again just now."
    )
    # The new player against every legal defence, to the end.
    open_lines, checked = roots, 0
    while open_lines:
        moves = play("direct", open_lines)
        following = []
        for s, m in zip(open_lines, moves, strict=True):
            s += m
            checked += 1
            if any(wins(x) for x in board(s)[:2]):
                continue
            replies = board(s)[2]
            assert replies, f"{s} is drawn"
            for r in replies:
                assert not any(wins(x) for x in board(s + r)[:2]), f"{s + r} is lost"
                following.append(s + r)
        open_lines = following
    print(
        f"The new player won from all {len(roots)}, against every legal defence, in {checked} decisions."
    )
    assert (len(roots), drawn) == (61, 16)


def tactic():
    manifest = ["--release", "--locked", "--manifest-path", "tactic/Cargo.toml"]
    sh("cargo", "build", *manifest)
    exe, study = "tactic/target/release/zero-tactic", Path("results/championship2")
    print("\n".join(sh(exe, "13402631126055463")))
    played = (study / "games-direct.txt").read_text().split()[8:]
    for clock in (25, 100, 250, 500, 1000):
        rows = (study / f"games-{clock}.txt").read_text().splitlines()
        played += [r.split()[2] for r in rows]
    assert len(played) == 5632
    # The last move of a finished game leaves no open position.
    lines = [s[:-1] for s in played]
    lines += [
        r.split()[1] for r in (root / "new-proofs.txt").read_text().splitlines()
    ]
    said = sh(
        exe, "check", lines=sorted({s[:n] for s in lines for n in range(len(s) + 1)})
    )
    print("\n".join(said))
    if not said[0].startswith("99248 positions"):
        sys.exit("This differs from the recorded number of positions")


def records():
    """The audits insist on the source of the matches, and the source has moved on since.
    So they run on a copy of the published revision, holding the records as they are here."""
    sys.stdout.flush()
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        tree = subprocess.run(
            ["git", "archive", PUBLISHED], stdout=subprocess.PIPE, check=True
        ).stdout
        subprocess.run(["tar", "-x", "-C", copy], input=tree, check=True)
        for part in ("results", "arena/Players"):
            shutil.rmtree(copy / part)
            shutil.copytree(part, copy / part)
        if Path("work/crossover").exists():
            (copy / "work").mkdir()
            (copy / "work/crossover").symlink_to(Path("work/crossover").resolve())
        for script in [
            "scripts/cup-audit.py",
            "championship2/audit.py",
            "scripts/test_discover.py",
        ]:
            print(f"\n{script}", flush=True)
            done = subprocess.run(
                [sys.executable, script],
                cwd=copy,
                env={**os.environ, "PYTHONPATH": "scripts:neural"},
            )
            if done.returncode:
                sys.exit(f"{script} failed")
        for part in ("results", "arena/Players"):
            if subprocess.run(["diff", "-rq", part, copy / part]).returncode:
                sys.exit("The audits changed the records")
    print("\nNo recorded result changed.")


if __name__ == "__main__":
    claims = {f.__name__: f for f in (discovery, failure, guarantees, tactic, records)}
    wanted = sys.argv[1:] or ["discovery"]
    if wanted == ["all"]:
        wanted = list(claims)
    if set(wanted) - set(claims):
        sys.exit(__doc__)
    for name in wanted:
        claims[name]()