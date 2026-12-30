"""Portable bitset interpreter of the frozen direction predicates. No move search."""

from shared_v import res, table, store
from games import game, evaluate
from certificate import dirs
import random
import json
import gzip


class Interpreter:
    def __init__(self, n, rules):
        self.n = n
        self.width = n + 1
        self.board = sum(((1 << n) - 1) << (j * self.width) for j in range(n))
        self.rules = [
            (d, [(i, w) for i, w in enumerate(bits) if w != 63])
            for d, bits in rules.items()
        ]

    def pack(self, positions):
        return sum(1 << (i + i // self.n) for i in positions)

    def cells(self, v):
        return [i for i in range(self.n**2) if v >> (i + i // self.n) & 1]

    def read(self, v, d):
        k = d[0] * self.width + d[1]
        return self.board & (v >> k if k >= 0 else v << -k)

    def infer(self, b):
        a, s = [self.pack(i for i, v in b.items() if v == sign) for sign in (1, -1)]
        h = self.board
        empty = h & ~(a | s)
        reach = []
        for d, row in self.rules:
            cur = self.read(empty, d)
            union = cur
            while cur:
                cur = self.read(cur, d)
                union |= cur
            reach.append((union, row))
        out = [0]
        for _ in range(self.n * self.n + 1):
            mark = out[-1]
            new = 0
            for own, other in [(a, s), (s, a)]:
                obs = (0, empty, own & ~mark, other & ~mark, own & mark, other & mark)
                cache = {}
                can = 0
                for available, row in reach:
                    possible = available & own & ~(mark | can)
                    for j, m in row:
                        if not possible:
                            break
                        if (j, m) not in cache:
                            z = sum(v for i, v in enumerate(obs) if m >> i & 1)
                            cache[j, m] = self.read(z, dirs[j])
                            if m & 1:
                                cache[j, m] |= h ^ self.read(h, dirs[j])
                        possible &= cache[j, m]
                    can |= possible
                new |= own & ~(mark | can)
            if not new:
                return out
            out.append(new | mark)
        raise AssertionError("non-monotone execution")


def rules():
    x = json.loads((res / "certificate.json").read_text())
    assert x["monotone"] and len(x["rows"]) == 8
    return {(y, x): row for y, x, *row in x["rows"]}


def verify():
    from coverage_v import grouped
    from parity import reference

    model = Interpreter(8, rules())
    total = 0
    for label, group in grouped():
        initial = [
            (
                sum(1 << i for i, c in b.items() if c == 1),
                sum(1 << i for i, c in b.items() if c == -1),
            )
            for b, _, _ in group
        ]
        for (b, _, _), mask in zip(group, reference(initial), strict=True):
            assert (
                model.pack(i for i in range(64) if mask >> i & 1) == model.infer(b)[-1]
            )
            total += 1
        print(label, total, flush=True)
    return total


def examine():
    rows = []
    records = []
    for n in (8, 10, 12, 16, 20, 32):
        program = Interpreter(n, rules())
        for biased in (False, True):
            seed = 851030 + n * 2 + int(biased)
            rng = random.Random(seed)
            seen = set()
            count = [0] * 9
            depth = 0
            exemplar = None
            while len(seen) < 256:
                seq = game(n, rng, biased)
                if not seq:
                    continue
                b, stats, flips = evaluate(n, seq)
                key = tuple(sorted(b.items()))
                if key in seen:
                    continue
                seen.add(key)
                truth = program.pack(set(b) - flips.keys())
                path = program.infer(b)
                known = path[-1]
                assert not known & ~truth
                additions = [
                    (path[min(j, len(path) - 1)]).bit_count() for j in (1, 5, 8, 64)
                ]
                fields = [truth.bit_count(), *additions, *stats, int(len(path) > 9)]
                for j, z in enumerate(fields):
                    count[j] += z
                if depth < len(path) - 1:
                    depth = len(path) - 1
                    exemplar = [
                        seq,
                        [program.cells(y ^ x) for x, y in zip(path, path[1:])],
                    ]
            rows.append([n, seed, int(biased), len(seen), *count, depth])
            records.append([n, int(biased), exemplar])
            print(rows[-1], flush=True)
    table(
        "size.csv",
        "n seed biased boards permanent one five eight converged visited passes leaves beyond_eight max_depth",
        rows,
    )
    store("size-examples.gz", gzip.compress(json.dumps(records).encode(), mtime=0))


if __name__ == "__main__":
    assert verify() == 19072
    examine()
