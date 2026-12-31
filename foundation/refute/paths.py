"""A single scoring program compiled over the original two native VALUE offers."""

from pathlib import Path
import sys

sys.path[:0] = ["foundation/coexist", "foundation/two"]
from players import load, out as previous, parents, vote, choose, context, moves
from functools import lru_cache
from hashlib import sha256
import json

out = Path("foundation/refute/results")
history = load(previous / "frozen.json")["models"]
objective = "othello/8x8/strict-win-against-all-replies/v1"


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def compile_program(gate):
    """Inline predicates, structural conjunctions and last-active-wins multiplexers."""
    nodes = []

    def emit(op, *args):
        item = [op, *args]
        if item not in nodes:
            nodes.append(item)
        return nodes.index(item)

    zero, one = emit("bit", 0), emit("bit", 1)

    def inline(program, default, other):
        mask = []
        result = default
        for e in program["entries"]:
            r = e["rule"]
            if not e["accepted"]:
                mask.append(zero)
                continue
            j = r["feature"]
            if j < 3:
                test = emit("test", j, r["cut"], r["above"])
            else:
                src = default if j < 9 else other
                test = emit("read", src, (j - 3) % 6, r["cut"], r["above"])
            if r["parent"] is not None:
                test = emit("and", mask[r["parent"]], test)
            mask.append(test)
            if e["authority"]["execution"]:
                result = emit("mux", test, other if r["challenge"] else default, result)
        return result

    a, b = (inline(m, zero, one) for m in parents)
    return dict(nodes=nodes, output=inline(gate, a, b))


def execute(program, x):
    bits = []
    for op, *args in program["nodes"]:
        if op == "bit":
            v = args[0]
        elif op == "test":
            i, t, above = args
            v = (x[i] > t) == above
        elif op == "read":
            s, i, t, above = args
            v = (x[3 + bits[s] * 6 + i] > t) == above
        elif op == "and":
            i, j = args
            v = bits[i] and bits[j]
        elif op == "mux":
            c, i, j = args
            v = bits[i] if bits[c] else bits[j]
        else:
            raise ValueError(op)
        bits.append(int(v))
    return bits[program["output"]]


@lru_cache(50000)
def native(b, p):
    legal = moves("o", b)
    if len(legal) == 1:
        return (legal[0],) * 2, None
    pair = tuple(choose("o", b, p, k) for k in (0, 1))
    return pair, context("o", b, p, pair) if pair[0] != pair[1] else None


def action(b, p, arm):
    a, x = native(b, p)
    return a[0] if x is None else a[vote(parents[arm], x)]


def composed(b, p, fit):
    a, x = native(b, p)
    if x is None:
        return a[0]
    m = a[execute(fit["compiled"], x)]
    pair = [action(b, p, k) for k in (0, 1)]
    expected = pair[vote(fit["local"], context("o", b, p, pair))]
    assert m == expected
    return m
