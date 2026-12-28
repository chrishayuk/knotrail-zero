"""Diagnostic only. Allow each side its own column permutation.

Factor (p, q) as (p, p after r). Checking observed action availability
commutes with a common column relabelling. This eliminates r candidates
before the expensive paired terminal test. No exam or model data.
"""
from itertools import permutations
from random import Random


def won(bits):
    for step in (1, 7, 6, 8):
        pair = bits & (bits >> step)
        if pair & (pair >> (2 * step)):
            return True
    return False


def game(rng):
    masks = [0, 0]
    heights = [0] * 7
    line = []
    for i in range(42):
        m = rng.choice([j for j, h in enumerate(heights) if h < 6])
        masks[i % 2] |= 1 << (7*m + heights[m])
        heights[m] += 1
        line.append(m)
        if won(masks[i % 2]):
            return line, True
    return line, False


def legal(r, line):
    # At each step compare the next actor's full legal action set.
    actual, mapped = [0]*7, [0]*7
    for i, m in enumerate(line[:-1]):
        n = r[m] if i % 2 else m
        actual[m] += 1
        mapped[n] += 1
        if any((actual[j] == 6) != (mapped[j if i % 2 else r[j]] == 6)
               for j in range(7)):
            return False
    return True


def preserves(p, r, line, win):
    masks = [0, 0]
    heights = [0] * 7
    for i, m in enumerate(line):
        j = p[r[m] if i % 2 else m]
        if heights[j] == 6:
            return False
        masks[i % 2] |= 1 << (7*j + heights[j])
        heights[j] += 1
        if won(masks[i % 2]) != (win and i == len(line) - 1):
            return False
    return True


def main():
    rng = Random(241221)
    games = [game(rng) for _ in range(256)]
    maps = list(permutations(range(7)))
    relative = maps
    print("games surviving_relative_maps remaining_pairs_before_terminal_test")
    for i, (line, _) in enumerate(games, 1):
        relative = [r for r in relative if legal(r, line)]
        if i & (i-1) == 0:
            print(i, len(relative), len(maps)*len(relative))
    survivors = [(p, r) for r in relative for p in maps
                 if all(preserves(p, r, *g) for g in games)]
    rng = Random(241222)
    holdout = [game(rng) for _ in range(4096)]
    print("first second held_out_failures")
    for p, r in survivors:
        fails = sum(not legal(r, g[0]) or not preserves(p, r, *g) for g in holdout)
        print("".join(map(str, p)), "".join(str(p[j]) for j in r), fails)


if __name__ == "__main__":
    main()
