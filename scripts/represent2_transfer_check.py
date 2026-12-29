"""Rebuild the autonomous compact student from recorded visits and unfinished games.

No opponent, solver, old student or privileged labels are loaded by the fits.
Match transcripts and archived student bytes are used only for the checks.
"""

import csv
import hashlib
from pathlib import Path
import subprocess
import tempfile

from represent2_self import key, mirror

lab = Path("work/represent2")
data = lab / "coverage"
student = lab / "renewal"
root = Path("results/represent2")
exe = "target/release/examples/relations"


def run(args, lines):
    return subprocess.check_output(
        args, input="".join(s + "\n" for s in lines), text=True
    ).splitlines()


def geometry(boards):
    rows = run([exe, "mine", "real"], boards)
    bits = sorted(
        int(r["shape"], 16)
        for r in csv.DictReader(rows)
        if int(r["minimum"]) >= max(32, len(boards) / 10)
    )
    return "/".join(f"{n:x}" for n in bits)


def rebuild(tmp):
    games = (student / "307120.games").read_text().splitlines()
    assert len(games) == 1024
    exclude = set((lab / "autonomous/exclude.txt").read_text().splitlines())
    positions = [
        (j, s[:n])
        for j, s in enumerate(games)
        for n in range(6, len(s) + 1)
        if key(s[:n]) not in exclude
    ]
    responses = run([exe + "_horizon"], (s for _, s in positions))[1::4]
    training = tmp / "states.txt"
    ends = {}
    with training.open("w") as f:
        for (j, s), r in zip(positions, responses, strict=True):
            horizon, pos, mask, _ = r.split()
            assert horizon == "2" and pos == s
            ends[j] = s
            if "0" in mask:
                print(j, s, mask, file=f)
                print(j, s.translate(mirror), mask[::-1], file=f)
    gate = geometry(ends.values())
    run([exe, "gate", training, "spread", gate, "80", "0", tmp / "program"], [])
    latest = {}
    for row in (data / "full.sources").read_text().splitlines():
        idx, s = row.split()
        if len(s) > len(latest.get(idx, "")):
            latest[idx] = s
    features = geometry(latest.values())
    print("Independent shape fits", gate, features, flush=True)
    run(
        [
            exe,
            "fit",
            data / "full.txt",
            "mixed",
            features,
            "307115",
            "256",
            "4",
            "16",
            "1e-05",
            "learn",
            tmp / "visit.diag",
        ],
        [],
    )
    scorer = tmp / "visit.diag.initial"
    program = tmp / "program.rules"
    for new, expected in [
        (training, "307120-1024.txt"),
        (program, "307120-1024-fit.rules"),
        (scorer, "compact-mixed.diag.initial"),
    ]:
        b = new.read_bytes()
        assert b == (student / expected).read_bytes(), expected
        print(hashlib.sha256(b).hexdigest(), expected)
    return scorer, gate, program


def replay(inputs, name, starts, mode):
    openings = (root / (starts + ".txt")).read_text().splitlines()
    records = [
        s.split()[8:]
        for s in (root / (name + ".txt")).read_text().splitlines()
        if s.split()[2] == "mixed-" + mode
    ]
    (games,) = records
    assert len(games) == 1024 and len(openings) == 512
    choices = []
    for i, g in enumerate(games):
        start = openings[i // 2]
        assert g.startswith(start)
        choices.extend((g[:t], g[t]) for t in range(len(start) + 1 - i % 2, len(g), 2))
    moves = run([exe + "_filter", "play", *inputs, mode], (s for s, m in choices))
    for (s, m), p in zip(choices, moves, strict=True):
        assert m == p, (name, mode, s, m, p)
    print(name, mode, len(games), "games", len(moves), "choices", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    with tempfile.TemporaryDirectory(dir=lab) as directory:
        student_spec = rebuild(Path(directory))
        for panel, starts in [
            ("bridge-games", "openings"),
            ("renewal-games", "renewal-starts"),
        ]:
            for mode in ("plain", "filter"):
                replay(student_spec, panel, starts, mode)
