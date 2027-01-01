"""Read observed board transitions. Learn which occupied coordinates never change in sample."""

import gzip
import subprocess
import sys
import json
import itertools
import numpy as np
from compare import folder, write, table, flipped, options

OFFSETS = [(dy, dx) for dy in range(-1, 2) for dx in range(-1, 2) if dx or dy]
NAMES = ["outside", "empty", "same", "different", "linked-same", "linked-different"]


def stream(seed):
    path = folder / f"random-{seed}.gz"
    if not path.exists():
        assert "run" in sys.argv
        lines = subprocess.check_output(
            ["work/iv/rules", "generate", str(seed), "2048"], text=True
        )
        logs = "".join(x.split()[-1] + "\n" for x in lines.splitlines())
        write(path, gzip.compress(logs.encode(), mtime=0))
    boards = []
    changes = []
    for line in gzip.decompress(path.read_bytes()).decode().splitlines():
        if len(line) < 96:
            continue
        b = {28: 1, 35: 1, 27: -1, 36: -1}
        changed = set()
        for t in range(len(line) // 2):
            m = line[2 * t : 2 * t + 2]
            side = (-1) ** t
            if m == "--":
                assert not options(b, side) and options(b, -side)
            else:
                move = int(m, 16)
                invert = flipped(b, side, move)
                assert move not in b and invert
                for a in [move, *invert]:
                    b[a] = side
                if t >= 32:
                    changed.update(invert)
            if t == 31:
                boards.append([b.get(i, 0) for i in range(64)])
        assert not options(b, 1) and not options(b, -1)
        changes.append([i in changed for i in range(64)])
    return np.array(boards, dtype=np.int8), np.array(changes)


def features(data, sites, links):
    board, changed = data
    sites = np.broadcast_to(sites, board.shape)
    t, i = np.nonzero((board != 0) & ~sites)
    labels = []
    masks = []
    for dy, dx in OFFSETS:
        x = i % 8 + dx
        y = i // 8 + dy
        off = (x < 0) | (x >= 8) | (y < 0) | (y >= 8)
        j = np.clip(8 * y + x, 0, 63)
        v = board[t, j] * board[t, i]
        conditions = [
            off,
            ~off & (v == 0),
            ~off & (v == 1),
            ~off & (v == -1),
            ~off & sites[t, j] & (v == 1),
            ~off & sites[t, j] & (v == -1),
        ]
        for kind, hit in enumerate(conditions[: 6 if links else 4]):
            masks.append(hit)
            labels.append([dy, dx, NAMES[kind]])
    return masks, labels, changed[t, i], t


def learn(data, sites, links):
    masks, labels, bad, games = features(data, sites, links)
    pool = []
    for size in [1, 2]:
        for keys in itertools.combinations(range(len(labels)), size):
            hit = masks[keys[0]] & masks[keys[-1]]
            if (
                hit.sum() >= 50
                and not (hit & bad).any()
                and len(np.unique(games[hit])) >= 50
            ):
                pool.append((keys, hit))
    cover = np.zeros_like(bad)
    selected = []
    while pool:
        keys, hit = max(pool, key=lambda p: (p[1] & ~cover).sum())
        if not (hit & ~cover).any():
            break
        selected.append([labels[k] for k in keys])
        cover |= hit
    return selected


def apply(data, sites, links, rules):
    masks, labels, bad, _ = features(data, sites, links)
    active = np.zeros_like(bad)
    for clause in rules:
        active |= np.logical_and.reduce(
            [masks[labels.index(predicate)] for predicate in clause]
        )
    return int(active.sum()), int((bad & active).sum())


def main():
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    programs = []
    for seed in range(672001, 672004):
        data = stream(seed)
        b, change = data
        sites = ((b != 0).sum(axis=0) >= 100) & ~(change & (b != 0)).any(axis=0)
        for links in [False, True]:
            rules = learn(data, sites, links)
            programs.append(
                dict(
                    seed=seed,
                    sites=np.flatnonzero(sites).tolist(),
                    links=links,
                    rules=rules,
                    train=apply(data, sites, links, rules),
                    games=len(b),
                )
            )
    write(folder / "persistence.json", (json.dumps(programs, indent=1) + "\n").encode())
    fresh = stream(672004)
    for p in programs:
        loci = np.isin(np.arange(64), p["sites"])
        chosen = (fresh[0] != 0) & loci
        hits, wrong = apply(fresh, loci, p["links"], p["rules"])
        rows.append(
            [
                p["seed"],
                int(p["links"]),
                p["games"],
                len(p["sites"]),
                len(p["rules"]),
                *p["train"],
                len(fresh[0]),
                chosen.sum(),
                (chosen & fresh[1]).sum(),
                hits,
                wrong,
            ]
        )
    table(
        "persistence.csv",
        "seed links games sites rules train_hits train_wrong fresh base_hits base_wrong extra_hits extra_wrong",
        rows,
    )


if __name__ == "__main__":
    main()
