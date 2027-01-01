from functools import lru_cache
from panel import apply, options, start


def replay(path):
    b = start()
    for i, m in enumerate(bytes.fromhex(path)):
        apply(b, "BW"[i % 2], m)
    return b, "BW"[(len(path) // 2) % 2]


def move(b, c, m):
    new = list(b)
    apply(new, c, m)
    return -solve("".join(new), "W" if c == "B" else "B")


@lru_cache(24000)
def solve(b, c):
    ms = options(b, c)
    other = "W" if c == "B" else "B"
    if not ms:
        return (
            -solve(b, other)
            if options(b, other)
            else int(b.count(c) > b.count(other)) - int(b.count(c) < b.count(other))
        )
    return max(move(b, c, m) for m in ms)
