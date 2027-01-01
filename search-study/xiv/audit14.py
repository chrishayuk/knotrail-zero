"""Independent Python replay. All changes to the XIII replay module are in memory."""

from collections import Counter
from statistics import mean
from common14 import training, held, policy, read, out, old, signature, cpu, receipt
from qualify14 import initial, tasks
from extra14 import extend, new_terms
from learn13 import predict
from audit12 import truth, c4_moves
import replay13 as py


def bind(key):
    s, arm, index = key.split("-")
    entries = policy(s, "restore")
    stop = len(entries) // 2
    index = int(index)
    if arm == "add":
        entries.append(policy(s, arm)[index])
        index = len(entries) - 1
    py.terms[:] = [
        (float(v.split()[1]), [tuple(map(int, p.split(","))) for p in v.split()[3:]])
        for v in entries
    ]
    py.policy.cache_clear()
    py.literals.cache_clear()

    def scores(a, b, p):
        v, conds = py.literals(p)
        for bit, flags in conds:
            v &= flags[1 if bit & a else 2 if bit & b else 0]
        low = high = group = 0.0
        while v:
            j = (v & -v).bit_length() - 1
            w = py.terms[j][0]
            high += w
            if j != index:
                low += w
                if j < stop:
                    group += w
            v &= v - 1
        return low, high, group

    py.evaluate = scores


def audit_trace(data, models, former):
    for (a, b, _), trace, r in zip(
        data["rows"], data["trace"], data["proof"], strict=True
    ):
        f, m, val, *rows = trace
        legal = c4_moves(a, b)
        scores = {j: py.evaluate(a, b, v) for j, v in legal.items()}
        assert rows == [[j, *v] for j, v in scores.items()]
        x = max(scores, key=lambda j: scores[j][0])
        y = max(scores, key=lambda j: scores[j][1])
        assert (x, y) == tuple(m[:2]) and x != y
        assert py.vector(a, b, legal, scores, x, y) == f
        assert m == [q[0] for q in r[1:]]
        for j, tag in enumerate(["ranks", "local", "expanded", "expanded"]):
            a1 = [predict(t[tag], f) for t in (former if j == 3 else models)]
            assert abs(mean(a1) - val[5 + j]) < 1e-12
            assert m[5 + j] == (y if mean(a1) > 0 else x)
            if j == 2:
                assert m[9] == (y if min(a1) > 0 else x)


def audit_game(data, counts):
    for kind, d in data.items():
        for i, (a, b, path) in enumerate(d["rows"]):
            u = v = 0
            for m in bytes.fromhex(path):
                u, v = py.play(u, v, m)
            assert (u, v) == (a, b)
            if kind == "games":
                assert py.game(a, b, True) + py.game(a, b, False) == d["scores"][i][7]
            else:
                r = d["proof"][i]
                if kind == "challenge":
                    exact = truth("c", [a, b, path])
                    assert max(exact.values()) == r[0] and all(
                        exact[m] == w for m, w, _ in r[1:]
                    )
                for k, j in ((0, 1), (1, 8)):
                    assert (
                        py.policy(a, b)[k] == r[j][0] and py.verify(a, b, k) == r[j][2]
                    )
            counts[kind] += 1


def main():
    t = cpu()
    seen = initial()
    fixtures = read(out / "screen.json")["fixtures"]
    fixtures.update(new_terms())
    ref = {signature(t) for s in training for t in policy(s, "restore")}
    ref.add(signature(policy(101, "restore")[176]))
    used = set()
    for key, rec in fixtures.items():
        s, arm, j = key.split("-")
        sig = signature(rec["term"])
        assert rec["term"] == policy(s, arm)[int(j)] and sig not in used
        used.add(sig)
        if arm != "train":
            assert sig not in ref and int(s) in held
        if arm == "add":
            assert sig not in set(map(signature, policy(s, "restore")))
    models = read(out / "trees.gz")
    former = read(old / "c-learn.gz")["models"]
    py.models = models
    counts = Counter()
    for key, file in [(k, f"{k}-{i}.gz") for k, i, _ in tasks()] + [
        (k, f"extra-{k}.gz") for k in sorted(new_terms())
    ]:
        data = read(out / file)
        extend(seen, data)
        bind(key)
        audit_trace(data["challenge"], models, former)
        audit_game(data, counts)
        print(file, dict(counts), flush=True)
    assert counts == dict(challenge=16896, roots=79872, games=39936)
    receipt("audit", t)


if __name__ == "__main__":
    main()
