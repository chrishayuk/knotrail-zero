"""Self-play reconstruction. Only positions, legal moves and own search visits."""

import csv
from hashlib import sha256
from pathlib import Path
import random
import runpy
import subprocess
import sys
import time

out = Path("results/represent2")
lab = Path("work/represent2/autonomous")
seeds = (307051, 307052)
engine = "target/release/examples/relations"
mirror = str.maketrans("0123456", "6543210")


def record(path, text):
    if path.exists():
        assert path.read_text() == text
    else:
        path.write_text(text)


def ledger(title, files):
    record(
        out / (title + ".sha256"),
        "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in files),
    )


def plan():
    # Only exclusions flow from the population builder. No labels or scores.
    baseline = runpy.run_path("scripts/crossover-reserve.py")
    key = baseline["key"]
    blocked = baseline["used"].copy()
    blocked.update(map(key, (out / "openings.txt").read_text().splitlines()))
    forbidden = {key(x["moves"]) for x in baseline["rows"]}
    for seed in range(301001, 301004):
        for r in Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines():
            i, s, *_ = r.split()
            if int(i) >= 1024:
                forbidden.add(key(s))
    forbidden.update(
        key(r.split()[2])
        for r in Path("work/represent2/fresh.txt").read_text().splitlines()
    )
    lab.mkdir(exist_ok=True)
    for seed in seeds:
        rng = random.Random(seed)
        starts = []
        while len(starts) < 768:
            s = "".join(str(rng.randrange(7)) for _ in range(6))
            if key(s) not in blocked:
                starts.append(s)
                blocked.add(key(s))
        record(lab / f"{seed}.starts", "\n".join(starts) + "\n")
    record(lab / "exclude.txt", "".join(".".join(k) + "\n" for k in sorted(forbidden)))


def key(s):
    columns = [""] * 7
    for i, m in enumerate(map(int, s)):
        columns[m] += "AB"[i % 2]
    return ".".join(min(columns, columns[::-1]))


def generate(seed):
    prefix = lab / str(seed)
    starts = prefix.with_suffix(".starts").read_text()
    stream = prefix.with_suffix(".visits")
    if not stream.exists():
        t = time.monotonic()
        p = subprocess.run(
            ["target/release/examples/relations_self", str(seed)],
            text=True,
            capture_output=True,
            input=starts,
            check=True,
        )
        print(seed, "generated", time.monotonic() - t, flush=True)
        record(stream, p.stdout)
    excluded = set((lab / "exclude.txt").read_text().splitlines())
    observations = {}
    next_line = dict(enumerate(starts.splitlines()))
    examples = []
    for row in stream.read_text().splitlines():
        i, s, c, *scores = row.split()
        game = int(i)
        assert s == next_line[game]
        next_line[game] = s + c
        v = list(map(int, scores))
        assert len(v) == 7 and sum(v) == 511 and v[int(c)] > 0
        if key(s) in excluded:
            continue
        observations[game] = s
        mask = "".join(
            "X" if s.count(str(a)) == 6 else str(int(5 * n >= 4 * max(v)))
            for a, n in enumerate(v)
        )
        if "0" in mask:
            examples.extend(
                [f"{game} {s} {mask}\n", f"{game} {s.translate(mirror)} {mask[::-1]}\n"]
            )
    # A short game can consist entirely of excluded transpositions.
    assert len(next_line) == 768 and all(len(s) > 6 for s in next_line.values())
    record(prefix.with_suffix(".n"), f"{len(observations)}\n")
    record(prefix.with_suffix(".txt"), "".join(examples))
    p = subprocess.run(
        [engine, "mine", "real"],
        input="\n".join(observations.values()) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    record(out / f"mine-self-{seed}.csv", p.stdout)
    print(seed, len(examples), anchors(seed), flush=True)


def anchors(seed):
    n = int((lab / f"{seed}.n").read_text())
    return "/".join(
        f"{i:x}"
        for i in sorted(
            int(r["shape"], 16)
            for r in csv.DictReader((out / f"mine-self-{seed}.csv").open())
            if int(r["minimum"]) >= max(32, n / 10)
        )
    )


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan()
    elif sys.argv[1] == "generate":
        for seed in seeds:
            generate(seed)
        ledger(
            "selfplay",
            sorted(
                p
                for p in lab.iterdir()
                if p.stem in set(map(str, seeds))
                and p.suffix in (".starts", ".visits", ".txt", ".n")
            )
            + [lab / "exclude.txt"],
        )
