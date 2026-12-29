"""Environment, censored observations and external geometry audit. No solver calls."""

import csv
import io
from pathlib import Path
from random import Random
import runpy
import subprocess

root = Path("results/discover")
lab = Path("work/discover")
binary = Path("target/release/examples")
games = [
    (7, 6, 4, True),
    (4, 4, 3, True),
    (3, 3, 3, False),
    (6, 5, 5, True),
    (5, 5, 4, False),
    (7, 4, 7, True),
    (8, 5, 4, True),
    (7, 6, 5, True),
]
seeds = (308001, 308002, 308003)


def save(path, text):
    if path.exists():
        assert path.read_text() == text, path
    else:
        path.write_text(text)


def write(name, header, rows):
    stream = io.StringIO()
    csv.writer(stream, lineterminator="\n").writerows([header.split(), *rows])
    save(root / (name + ".csv"), stream.getvalue())


def run(name, args, lines):
    return subprocess.check_output(
        [binary / name, *map(str, args)],
        text=True,
        input="".join(f"{line}\n" for line in lines),
    ).splitlines()


def exclusion():
    previous = runpy.run_path("scripts/crossover-reserve.py")
    key = previous["key"]
    avoid = previous["used"].copy()
    for p in [
        *Path("results/represent2").glob("*starts.txt"),
        Path("results/represent2/openings.txt"),
        Path("results/represent/openings.txt"),
        Path("results/represent/followup-openings.txt"),
        Path("results/privileged/openings.txt"),
    ]:
        for s in p.read_text().splitlines():
            avoid.update((key(s), key(s[:6])))
    for p in [
        Path("work/represent2/coverage/full.sources"),
        Path("work/represent2/fresh.txt"),
    ]:
        avoid.update(
            key(s)
            for row in p.read_text().splitlines()
            if len(s := row.split()[-1]) == 8
        )
    for p in [
        *Path("work/zero-iii").glob("path-30100?.txt"),
        *Path("work/represent2/coverage").glob("*.visits"),
        *Path("work/represent2/autonomous").glob("*.visits"),
    ]:
        avoid.update(
            key(s)
            for row in p.read_text().splitlines()
            if len(s := row.split()[1]) == 8
        )
    avoid.update(
        key(s[:8])
        for s in Path("work/represent2/renewal/307120.games").read_text().splitlines()
        if len(s) >= 8
    )
    rng = Random(308000)
    starts = []
    while len(starts) < 256:
        s = "".join(str(rng.randrange(7)) for _ in range(8))
        if previous["valid"](s) and key(s) not in avoid and key(s[:6]) not in avoid:
            starts.append(s)
            avoid.update([key(s[:6]), key(s)])
    save(root / "starts.txt", "\n".join(starts) + "\n")
    return key, avoid


def winning(w, h, k):
    return {
        sum(1 << ((y + j * dy) * 8 + x + j * dx) for j in range(k))
        for dx, dy in [(1, 0), (0, 1), (1, 1), (-1, 1)]
        for x in range(w)
        for y in range(h)
        if 0 <= x + (k - 1) * dx < w and y + (k - 1) * dy < h
    }


def expand(w, h, shapes):
    result = set()
    for m in shapes:
        points = [(i % 8, i // 8) for i in range(64) if m >> i & 1]
        for a in (-1, 1):
            for x in range(w):
                for y in range(h):
                    translated = [(x + a * u, y + v) for u, v in points]
                    if all(0 <= c < w and 0 <= r < h for c, r in translated):
                        result.add(sum(1 << (8 * r + c) for c, r in translated))
    return result


def generate(game, seed, n, exclude, inspect=None):
    w, h, k, gravity = game
    endings = winning(w, h, k)
    through = {i: [m for m in endings if m >> i & 1] for i in range(w * h + 8 * h)}
    rng = Random(seed)
    key, blocked = exclude
    samples = []
    while len(samples) < n:
        state = [0, 0]
        letters = ""
        heights = [0] * w
        pending = []
        for t in range(w * h):
            if gravity:
                legal = [x + 8 * heights[x] for x in range(w) if heights[x] < h]
            else:
                legal = [
                    x + 8 * y
                    for x in range(w)
                    for y in range(h)
                    if not ((state[0] | state[1]) >> (x + 8 * y) & 1)
                ]
            i = rng.choice(legal)
            letters += str(i % 8)
            if game == games[0] and t in (5, 7) and key(letters) in blocked:
                break
            own = state[t % 2]
            if inspect is not None:
                for j in legal:
                    mask = own | 1 << j
                    pending.append((own, j, any(mask & m == m for m in through[j])))
            if t == w * h - 1 or any((own | 1 << i) & m == m for m in through[i]):
                samples.append((letters[:-1], *state))
                for event in pending:
                    inspect(*event)
                break
            state[t % 2] |= 1 << i
            heights[i % 8] += 1
    return samples


def study():
    lab.mkdir(exist_ok=True, parents=True)
    block = exclusion()
    rows = []
    audit = []
    for ix, game in enumerate(games):
        w, h, k, g = game
        name = f"{w}x{h}-k{k}-" + ("gravity" if g else "free")
        expected = winning(w, h, k)
        models = []
        for seed in seeds:
            obs = generate(game, seed, 2048, block)
            if not ix:
                save(lab / f"{seed}.games", "".join(s + "\n" for s, _, _ in obs))
            for n in [32, 128, 512, 2048]:
                lines = run("discover", [w, h], (f"{a:x} {b:x}" for _, a, b in obs[:n]))
                _, total, absent = lines[-1].split()
                masks = {int(s, 16): int(t) for s, t in map(str.split, lines[:-1])}
                if not ix and n == 2048:
                    old = csv.DictReader(
                        run("relations", ["mine", "real"], (s for s, _, _ in obs))
                    )
                    check = {
                        int(r["shape"], 16): int(r["minimum"])
                        for r in old
                        if int(r["minimum"]) >= n / 10
                    }
                    assert masks == check and int(total) == 1296603
                actual = expand(w, h, masks)
                rows.append(
                    [
                        name,
                        seed,
                        n,
                        total,
                        absent,
                        len(masks),
                        len(expected),
                        len(expected - actual),
                        len(actual - expected),
                        int(expected == actual),
                        "/".join(f"{m:x}" for m in sorted(masks)),
                    ]
                )
            models.append(actual)
            print(name, seed, rows[-1][-4:], flush=True)
        counts = [[0] * 4 for _ in seeds]
        predictions = [
            {j: [m for m in model if m >> j & 1] for j in range(64)} for model in models
        ]

        def inspect(own, j, truth):
            for q, bycell in enumerate(predictions):
                found = any((own | 1 << j) & m == m for m in bycell[j])
                counts[q][2 * int(truth) + int(found)] += 1

        generate(game, 308004, 512, block, inspect)
        audit.extend([[name, seed, *c] for seed, c in zip(seeds, counts, strict=True)])
        write(
            "geometry-" + str(ix),
            "game seed n orbits absent selected true_placements missing extra exact masks",
            rows[-12:],
        )
    write(
        "geometry",
        "game seed n orbits absent selected true_placements missing extra exact masks",
        rows,
    )
    write("placements", "game seed tn fp fn tp", audit)


if __name__ == "__main__":
    study()
