"""Connect Four local observations supplied to the paired action learner."""


def activity(b, x):
    y = (((b[0] | b[1]) >> (7 * x)) & 63).bit_count()
    assert y < 6

    def ray(dx, dy, t):
        count = 0
        i, j = x + dx, y + dy
        while 0 <= i < 7 and 0 <= j < 6 and (b[t] >> (7 * i + j)) & 1:
            count += 1
            i += dx
            j += dy
        return count

    values = []
    for t in (0, 1):
        v = sorted(
            (
                ray(dx, dy, t) + ray(-dx, -dy, t)
                for dx, dy in [(1, 0), (0, 1), (1, 1), (1, -1)]
            ),
            reverse=True,
        )
        values.extend(v[:2] + [sum(v)])
    return [y] + values


def pair_view(b, a, c):
    return [(b[0] | b[1]).bit_count()] + activity(b, a) + activity(b, c)


def propose(b, source, opts, rank, permit, choose):
    others = sorted(set(opts) - set(source))
    a = source[0]
    if not others:
        return None, a
    best = others[0]
    for c in others[1:]:
        if choose(rank, pair_view(b, best, c)):
            best = c
    return best, best if choose(permit, pair_view(b, a, best)) else a
