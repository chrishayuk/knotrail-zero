"""Separate cross-game check. The learner receives censored occupancy only."""

import runpy
import subprocess
from pathlib import Path
from loop import closure
from util import table
from transfer import bit, members


def candidates(w, h):
    board = bit(8 * y + x for y in range(h) for x in range(w))
    pool = set()
    for dx in range(w):
        for dy in range(h):
            if dx + dy == 0:
                continue
            d = dx + 8 * dy
            gate = bit(8 * y + x for y in range(dy, h) for x in range(dx, w))
            for level in closure(1, lambda m: (m << d) & gate, board)[1:]:
                assert sorted(members(level)) == [
                    j * d for j in range(level.bit_count())
                ]
                assert (level.bit_count() - 1) * dx < w and (
                    level.bit_count() - 1
                ) * dy < h
                assert level.bit_count() >= 2
                pool.add(level)
    return pool


def evaluate(shape, planes, w, h):
    points = list(members(shape))
    width = max(p % 8 for p in points)
    height = max(p // 8 for p in points)
    votes = [0] * len(points)
    for y in range(h - height):
        for x in range(w - width):
            for reverse in [False, True]:
                data = [
                    planes[(y + p // 8) * 8 + x + (width - p % 8 if reverse else p % 8)]
                    for p in points
                ]
                prefix = [-1]
                for col in data:
                    prefix.append(prefix[-1] & col)
                if prefix[-1]:
                    return None
                suffix = -1
                for j in reversed(range(len(points))):
                    votes[j] += (prefix[j] & suffix).bit_count()
                    suffix &= data[j]
    return min(votes)


def discover(w, h, obs):
    planes = [bit(i for i, v in enumerate(obs) if v >> a & 1) for a in range(8 * h)]
    threshold = max(32, (len(obs) + 19) // 20)
    return [
        (shape, evaluate(shape, planes, w, h)) for shape in sorted(candidates(w, h))
    ], threshold


def main():
    lab = Path("work/persist")
    source = Path("examples/discover.rs").read_text()
    # Local copy of the fixed-template arm with one extra slot.
    source = (
        source.replace("!0u64; 7", "!0u64; 8")
        .replace("; 6]", "; 7]")
        .replace("used == 6", "used == 7")
    )
    (lab / "extra.rs").write_text(source)
    exe = lab / "extra"
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            lab / "extra.rs",
            "-o",
            exe,
        ],
        check=True,
    )
    ref = runpy.run_path("scripts/discover.py")
    game = ref["games"][5]
    w, h, k, _ = game
    rows = []
    loose = []
    for seed in ref["seeds"]:
        samples = ref["generate"](game, seed, 2048, (None, None))
        raw = "".join(f"{a:x} {b:x}\n" for _, a, b in samples)
        fixed = subprocess.check_output(
            [exe, str(w), str(h)], input=raw, text=True
        ).splitlines()
        _, total, absent = fixed[-1].split()
        expanded = {int(line.split()[0], 16) for line in fixed[:-1]}
        for count in [32, 128, 512, 2048]:
            obs = [v for _, a, b in samples[:count] for v in (a, b)]
            claims, threshold = discover(w, h, obs)
            chosen = {
                m
                for m, support in claims
                if support is not None and support >= threshold
            }
            unseen = {m for m, v in claims if v is not None}
            truth = ref["winning"](w, h, k)
            relax = ref["expand"](w, h, unseen)
            loose.append(
                [seed, count, len(unseen), len(truth - relax), len(relax - truth)]
            )
            actual = ref["expand"](w, h, chosen)
            support = [s for m, s in claims if ref["expand"](w, h, [m]) == truth]
            rows.append(
                [
                    seed,
                    count,
                    len(claims),
                    sum(s is not None for _, s in claims),
                    threshold,
                    *support,
                    len(chosen),
                    len(truth - actual),
                    len(actual - truth),
                ]
            )
        rows.append(
            [
                seed,
                "expanded",
                total,
                absent,
                threshold,
                "-",
                len(expanded),
                len(truth - ref["expand"](w, h, expanded)),
                len(ref["expand"](w, h, expanded) - truth),
            ]
        )
    table("relax.csv", "seed games absent missing extra", loose)
    table(
        "seven.csv",
        "seed games candidates absent threshold support selected missing extra",
        rows,
    )


if __name__ == "__main__":
    main()
