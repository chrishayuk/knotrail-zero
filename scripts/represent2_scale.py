"""Subsets, label-permutation controls and independent training histories."""

from random import Random
import sys
from privileged_data import split, save, digest
from represent2_mine import samples
from represent2_fit import Arm, batch, lab
from represent2_scores import table

limits = (8, 32, 128, 512, 1024)
seeds = range(301001, 301004)
mirror = str.maketrans("0123456", "6543210")


def randomize(rows):
    rng = Random(307030)
    for a, b in rows:
        g, s, label = a.split()
        good = [c for c in label if c != "X"]
        rng.shuffle(good)
        mask = "".join(good.pop() if c != "X" else "X" for c in label)
        assert sorted(mask) == sorted(label)
        yield (f"{g} {s} {mask}\n", f"{g} {s.translate(mirror)} {mask[::-1]}\n")


def prepare():
    games = samples()
    train, _ = split()
    headers = {(seed, int(s.split()[0])): 0 for seed, _, s in train}
    labels = dict(r.split() for r in open("work/privileged/fit.txt"))
    source = (lab / "examples.txt").read_text().splitlines(True)
    groups = {k: [] for k in headers}
    cursor = 0
    for seed, _, line in train:
        i, s, *_ = line.split()
        if len(set(labels[s]) - {"X"}) < 2:
            continue
        a, b = source[cursor : cursor + 2]
        assert a.split()[:2] == [i, s] and b.split()[1] == s.translate(mirror)
        groups[seed, int(i)].append((a, b))
        cursor += 2
    assert cursor == len(source)
    records = []
    for k in [*limits, *seeds]:

        def take(seed, i):
            return seed == k if k in seeds else i < k

        game_count = sum(take(*g) for g in games)
        rows = [r for g, rs in groups.items() if take(*g) for r in rs]
        "full" if k == 1024 else str(k)
        for change in ("true", "random") if k in limits else ("true",):
            selected = rows if change == "true" else list(randomize(rows))
            output = lab / f"{change}-{k}.txt"
            text = "".join(a + b for a, b in selected)
            if k == 1024 and change == "true":
                assert text == "".join(source)
            save(output, text)
            records.append([k, change, game_count, len(rows), digest(output)])
    table("splits", "panel labels games rows sha256", records)
    return {k: n for k, _, n, _, _ in records}


def arms(mode):
    n = prepare()
    if mode == "curves":
        return {
            f"{arm}-{k}": Arm(arm, data=f"true-{k}", geometry=str(k), n_games=n[k])
            for k in limits[:-1]
            for arm in ("raw", "spread")
        }
    if mode == "negative":
        return {
            f"permuted-{k}": Arm(
                "spread",
                data=f"random-{k}",
                geometry=str(k) if k != 1024 else "full",
                n_games=n[k],
            )
            for k in limits
        }
    if mode == "histories":
        return {
            f"{arm}-{k}": Arm(arm, data=f"true-{k}", geometry=str(k), n_games=n[k])
            for k in seeds
            for arm in ("raw", "spread")
        }
    if mode == "repeats":
        return {
            f"{arm}-{k}": Arm(arm, seed=k)
            for k in (307031, 307032)
            for arm in ("raw", "spread")
        }
    raise ValueError(mode)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        prepare()
    for group in sys.argv[1:]:
        batch(group, arms(group))
