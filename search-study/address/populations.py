"""Generate new legal trajectories. No labels are used to accept a family."""

from logbook import prior, save, load
from fetch import raw  # noqa: F401
from games import game, replay
from rounds import state
from compare import options, flipped, sym
import random
import gzip
import sys


def fresh():
    rng = random.Random(681704)
    paths = []
    while len(paths) < 1152:
        seq = game(8, rng, False)
        if not seq:
            continue
        b, s = replay(8, seq)
        path = bytearray(a if a >= 0 else 64 for a in seq)
        while True:
            legal = options(b, s)
            if not legal and not options(b, -s):
                break
            m = 64
            if legal:
                m = rng.choice(legal)
                b.update(dict.fromkeys([m, *flipped(b, s, m)], s))
            path.append(m)
            s = -s
        paths.append(path.hex())
    return paths


def league():
    paths = {}
    for h in range(4):
        for k in range(3):
            for row in load(f"games-{h}-{k}.gz"):
                j, a, s, _, path = row.split()
                if a == "0":
                    paths[int(j), k, int(s)] = path
    assert len(paths) == 1152
    return [paths[i] for i in sorted(paths)]


def prefixes(path):
    seq = [m if m < 64 else -1 for m in bytes.fromhex(path)]
    b, s = replay(8, seq)
    assert not options(b, s) and not options(b, -s)
    for t in range(len(seq) - 1, 0, -1):
        b, s = replay(8, seq[:t])
        if len(b) < 55:
            break
        yield b, s, t


def siblings(b, side, remaining):
    # Permute seven actual placements, pruning illegal and pass branches.
    frontier = {state(b, side): (b, bytes())}
    for _ in range(7):
        children = {}
        for board, prefix in frontier.values():
            for m in remaining:
                if m in board:
                    continue
                take = flipped(board, side, m)
                if take:
                    child = board | dict.fromkeys([m, *take], side)
                    children.setdefault(
                        state(child, -side), (child, prefix + bytes([m]))
                    )
        side = -side
        frontier = children
    for key, (board, suffix) in frontier.items():
        if len(options(board, side)) == 2:
            yield key, suffix


def main(panel):
    paths = fresh() if panel == "random" else league()
    save(f"{panel}.txt", "".join(p + "\n" for p in paths))
    excluded = set()
    for k in range(3):
        for r in prior.lines(f"experience-{k}.gz"):
            a, b = map(int, r.split()[2:4])
            if 56 <= (a | b).bit_count() < 60:
                excluded.add(sym(a, b))
    challenge = sym((1 << 56) | (1 << 57), 0)
    ordinary = {}
    families = {}
    origins = set()
    for j, path in enumerate(paths):
        for b, s, t in prefixes(path):
            pos = state(b, s)
            if len(b) >= 56 and len(options(b, s)) > 1:
                if len(b) >= 60 or sym(*pos) not in excluded:
                    ordinary.setdefault(pos, f"{j} {t}")
            if len(b) != 55 or len(origins) >= 128:
                continue
            moves = bytes.fromhex(path)[t : t + 7]
            if len(moves) != 7 or 64 in moves:
                continue
            empty = sum(1 << m for m in range(64) if m not in b and m not in moves)
            if sym(empty, 0) == challenge:
                continue
            children = list(siblings(b, s, moves))
            if len(children) < 2:
                continue
            origins.add(j)
            for pos, tail in children:
                families.setdefault(pos, f"{j} {t} {tail.hex()}")
    assert len(origins) == 128
    for name, entries in [("ordinary", ordinary), ("families", families)]:
        payload = "".join(f"{a} {b} {r}\n" for (a, b), r in entries.items())
        save(f"{panel}-{name}.gz", gzip.compress(payload.encode(), mtime=0))
        print(panel, name, len(entries), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
