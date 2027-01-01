"""Does any *earlier acquired* activation have a nonzero signed contrast?"""

from witness_check import terms
from inspect_case import source, closure, signals
from witness import diff
from score import replay
from measure import load
from data import out, put


def explain(d):
    k = d["k"]
    base = (k + 1) % 3
    table = source(base)[1]
    model = terms(k, d["depth"])
    ids = {r[0]: r for r in model}
    a, b = d["moves"]
    vectors = {n: [] for n in ids}
    worlds = []
    for index in range(8):
        path = bytes(
            d["prefix"] + [d["choices"][2 * j + ((index >> j) & 1)] for j in range(3)]
        )
        board, c = replay(path.hex())
        marked = closure([0 if x == "." else 1 if x == c else 2 for x in board], table)

        def activations(move):
            mask = signals(marked, move)
            result = {0: 1}
            for ident, x, y, _, par, _, _ in model:
                result[ident] = (mask[x] & mask[y]).bit_count() if result[par] else 0
            return result

        u, v = activations(a), activations(b)
        for n in vectors:
            vectors[n].append(v[n] - u[n])
        worlds.append(dict(board="".join(board), side=c))
    assert [sum(ids[n][5] * q[i] for n, q in vectors.items()) for i in range(8)] == d[
        "learned"
    ]
    nonzero = [
        dict(node=n, weight=ids[n][5], vector=q, contrast=diff(q))
        for n, q in vectors.items()
        if diff(q)
    ]
    assert sum(r["weight"] * r["contrast"] for r in nonzero) == d["total"]
    chain = []
    n = d["node"]
    while n:
        chain.append(n)
        n = ids[n][4]
    stage = 1 + (d["node"] - 1200) // 20
    old = load(f"run-{k}-D-32.json.gz")[stage - 1]
    assert all(t[:6] == model[i][:6] for i, t in enumerate(old["terms"]))
    return dict(
        history=k,
        target=d["node"],
        depth=len(chain),
        stage=stage,
        dependency=chain[::-1],
        previous=len(old["terms"]),
        earlier_active=[r["node"] for r in nonzero if r["node"] < d["node"]],
        nonzero=nonzero,
        worlds=worlds,
    )


if __name__ == "__main__":
    result = [explain(d) for d in load("certificates.json.gz")]
    put(out / "expanded.json.gz", result)
    for d in result:
        if d["depth"] >= 3:
            print(
                d["history"],
                d["dependency"],
                d["stage"],
                d["previous"],
                [(r["node"], r["contrast"]) for r in d["nonzero"]],
            )
