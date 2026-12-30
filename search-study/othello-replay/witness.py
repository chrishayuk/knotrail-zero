weights = [1, -1, -1, 1, -1, 1, 1, -1]
delta = [(0, 1), (1, 1), (0, 2), (1, 2), (2, 2), (0, 3), (1, 3), (0, 4)]
basis = [(i, j) for i in range(48) for j in range(i, 48) if i == j or i // 6 != j // 6]
assert len(basis) == 1056


def near(i, y, x):
    a, b = divmod(i, 8)
    a += y
    b += x
    return a * 8 + b if 0 <= a < 8 and 0 <= b < 8 else -1


def signals(x, p):
    words = [0] * 48
    for i, (dy, dx) in enumerate(delta):
        for t in range(8):
            y, u = (dx, dy) if t & 1 else (dy, dx)
            q = near(p, -y if t & 2 else y, -u if t & 4 else u)
            category = 0 if q < 0 else [1, 2, 3, 2, 3][x[q]]
            words[6 * i + category] |= 1 << t
            if q >= 0 and x[q] > 2:
                words[6 * i + x[q] + 1] |= 1 << t
    return words


def diff(a):
    return sum(u * v for u, v in zip(weights, a, strict=True))


def cuts(worlds):
    switches = [[] for _ in range(3)]
    for j in range(64):
        varying = [
            b
            for b in range(3)
            if any(worlds[t][j] != worlds[t ^ (1 << b)][j] for t in range(8))
        ]
        assert len(varying) <= 1
        if varying:
            switches[varying[0]].append(j)
    assert all(switches)
    return switches
