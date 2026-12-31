"""Generate all autonomous decisions before measuring the fixed policies."""

import sys

sys.path.insert(0, "foundation/coexist")
from exam import seen_training
from paths import out, previous, load
from paths import action, composed, context, sha256
from players import (
    Random,
    key,
    replay,
    draw,
    write,
    roots,
    cases,
    moves,
    outcome,
    advance,
)
from certify_path import scope, run, investigate


def evaluate(root, p, fits):
    binding = scope(p)
    rng = Random(sha256(("refute/v1/" + root).encode()).digest())
    tapes = [rng.getrandbits(64) for _ in range(8)]
    probes = [
        run(root, p, binding, q, tapes[:4])
        for q in [None] + [r["reply"]["model"] for r in fits]
    ]
    strong = run(root, p, binding, "value", tapes[:1])
    eight = [[investigate(root, p, k, None, t) for k in (0, 1)] for t in tapes]
    x = context("o", root, p, [action(root, p, k) for k in (0, 1)])
    proofs = []
    for j in range(5):
        line = []

        def visit(s, t, side):
            legal = moves("o", s)
            if not legal:
                return outcome("o", s) == side
            if side == 1:
                m = action(s, t, j) if j < 2 else composed(s, t, fits[j - 2])
                line.append(m)
                return visit(advance("o", s, m), t + (m,), -1)
            return all(visit(advance("o", s, m), t + (m,), 1) for m in legal)

        proofs.append([int(visit(root, p, 1)), bytes(line).hex()])
    return dict(
        root=bytes(p).hex(),
        binding=binding,
        probes=probes,
        strong=strong,
        eight=eight,
        x=x,
        proofs=proofs,
    )


if __name__ == "__main__":
    fits = load(out / "frozen.json")
    seen = seen_training()
    for name in ["first", "second", "replica"]:
        data = load(previous / f"{name}.gz")
        for item in data["rows"] if name == "replica" else data:
            seen.add(key("o", replay("o", bytes.fromhex(item["root"]))))
    print("Earlier panels excluded", flush=True)
    for j, name in enumerate(["first", "second", "diagnostic"]):
        rng = Random(920500 + j)
        rows = []
        for i in range(3 if j == 2 else 2048):
            if j == 2:
                p = tuple(roots[cases[i]])
                s = replay("o", p)
            else:
                p, s = draw(rng, seen)
            rows.append(evaluate(s, p, fits))
            if len(rows) % 512 == 0:
                print(name, len(rows), flush=True)
        write(out / f"{name}.gz", rows)
