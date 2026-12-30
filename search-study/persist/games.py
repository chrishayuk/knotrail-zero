"""Generate legal variable-width games. Directed sampling is for evaluation only."""

from util import out, save
import random
import gzip
import json

sizes = (8, 10, 12, 16, 20)


def shift(v, d):
    return v << d if d >= 0 else v >> -d


def game(n, rng, challenge):
    w = n + 1
    row = (1 << n) - 1
    mask = sum(row << (w * i) for i in range(n))
    a = (n // 2 - 1) * (w + 1)
    mine = (1 << (a + 1)) | (1 << (a + w))
    theirs = (1 << a) | (1 << (a + w + 1))
    dirs = (1, -1, w, -w, w - 1, 1 - w, w + 1, -1 - w)
    history = []
    passes = 0
    for _ in range(2 * n * n):
        if (mine | theirs).bit_count() == n * n - 4:
            return history
        moves = 0
        for d in dirs:
            cur = shift(mine, d) & theirs
            while cur:
                step = shift(cur, d)
                moves |= step
                cur = step & theirs
        moves &= mask & ~(mine | theirs)
        if not moves:
            if passes:
                return
            passes = 1
            mine, theirs = theirs, mine
            history.append(-1)
            continue
        passes = 0
        if challenge:
            preferred = moves & (row if len(history) % 2 == 0 else ~row)
            if preferred:
                moves = preferred
        for _ in range(rng.randrange(moves.bit_count())):
            moves &= moves - 1
        move = moves & -moves
        y, x = divmod(move.bit_length() - 1, w)
        history.append(y * n + x)
        taken = 0
        for d in dirs:
            line = 0
            pos = shift(move, d)
            while pos & theirs:
                line |= pos
                pos = shift(pos, d)
            if pos & mine:
                taken |= line
        assert taken
        mine, theirs = theirs ^ taken, mine | taken | move
    raise AssertionError


def initial(n):
    a = (n // 2 - 1) * (n + 1)
    return {a: -1, a + 1: 1, a + n: 1, a + n + 1: -1}


def capture(b, n, p, side):
    if p in b:
        return []
    y, x = divmod(p, n)
    assert 0 <= y < n
    inv = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == dx == 0:
                continue
            line = []
            r, c = y + dy, x + dx
            while 0 <= r < n and 0 <= c < n:
                v = b.get(r * n + c)
                if v != -side:
                    if v == side:
                        inv.extend(line)
                    break
                line.append(r * n + c)
                r += dy
                c += dx
    return inv


def replay(n, path):
    b = initial(n)
    side = 1
    for p in path:
        if p == -1:
            assert not any(capture(b, n, i, side) for i in range(n * n))
            assert any(capture(b, n, i, -side) for i in range(n * n))
        else:
            inv = capture(b, n, p, side)
            assert inv
            b.update(dict.fromkeys(inv + [p], side))
        side = -side
    return b, side


def visit(n, b, side, empty, path, stats, witness):
    moves = False
    stats[0] += 1
    for p in sorted(empty):
        inv = capture(b, n, p, side)
        if not inv:
            continue
        moves = True
        before = b | dict.fromkeys(inv + [p], side)
        for a in inv:
            witness.setdefault(a, path + [p])
        visit(n, before, -side, empty - {p}, path + [p], stats, witness)
    if not moves:
        if any(capture(b, n, p, -side) for p in empty):
            stats[1] += 1
            visit(n, b, -side, empty, path + [-1], stats, witness)
        else:
            stats[2] += 1


def evaluate(n, path):
    b, side = replay(n, path)
    empty = set(range(n * n)) - b.keys()
    assert len(empty) == 4
    stats = [0] * 3
    witness = {}
    visit(n, b, side, empty, [], stats, witness)
    return b, stats, {i: path for i, path in witness.items() if i in b}


def collect(n):
    rng = random.Random(674000 + n)
    roots = {}
    while len(roots) < 128:
        path = game(n, rng, False)
        if path:
            b, side = replay(n, path)
            roots.setdefault((tuple(sorted(b.items())), side), path)
    paths = list(roots.values())
    # Ask only for a difficult legal example. The designated colour tries
    # to fill row one. Its opponent avoids that row when possible.
    rng = random.Random(674100 + n)
    best = -1
    for j in range(2000):
        path = game(n, rng, True)
        if not path:
            continue
        b, side = replay(n, path)
        length = next((a for a in range(n) if b.get(a) != 1), n)
        # Ensure the other end cannot initiate a second inward wave.
        if b.get(n - 1) == 1:
            continue
        if length > best:
            best = length
            chosen = path
        if length == n - 1:
            break
    print(n, j + 1, best, flush=True)
    assert best >= min(8, n - 1)
    save(
        f"games-{n}.gz",
        gzip.compress(
            json.dumps(dict(random=paths, stress=chosen, trials=j + 1)).encode(),
            mtime=0,
        ),
    )


def load(n):
    return json.loads(gzip.decompress((out / f"games-{n}.gz").read_bytes()))


if __name__ == "__main__":
    for n in sizes:
        collect(n)
