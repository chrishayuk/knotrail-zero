"""Read-only strategy comparison and independent endgame receipts."""

from common import load, write, out, digest
from collect import exclusion, mark, fresh, rows
from world import context, advance, moves, outcome
from evidence import direct, pair, Random
from qualification import candidate
from functools import lru_cache
import subprocess


def sealed():
    hashes = load(out / "all-sealed.json")
    assert len(hashes) == 42
    models = {}
    for k, sha in hashes.items():
        f = load(out / f"{k}.json")
        assert digest(f) == sha
        models[k] = f["model"]
    return models


def heldout():
    seen = exclusion()
    for h in range(6):
        for r in rows(h):
            mark(seen, bytes.fromhex(r["id"]), True)
    return seen


@lru_cache(150000)
def observe(b, p):
    a = tuple(direct("o", b, p, k) for k in (0, 1))
    return a, context("o", b, p, a) if a[0] != 64 else None


def proof(b, p, kind, model=None, release=None):
    stream = []
    releases = 0

    def visit(b, p, side, chosen, age):
        nonlocal releases
        ms = moves("o", b)
        if not ms:
            return outcome("o", b) == side
        if side < 0:
            return all(visit(advance("o", b, m), p + (m,), 1, chosen, age) for m in ms)
        a, x = observe(b, p)
        if x is not None:
            if kind in ("A", "B"):
                chosen = int(kind == "B")
            elif kind in ("neutral", "strict"):
                chosen = int(a[0] != a[1] and candidate(model, x))
            elif chosen is None or kind == "renew" or (kind == "two" and age == 2):
                chosen = candidate(model, x)
                age = 0
            elif kind in ("release", "reverse") and chosen and candidate(release, x):
                chosen = 0
                releases += 1
            age += 1
        m = a[chosen or 0]
        stream.append(m)
        return visit(advance("o", b, m), p + (m,), -1, chosen, age)

    return int(visit(b, p, 1, None, 0)), bytes(stream).hex(), releases


def earliest(b, p):
    # Follow shared decisions and all possible opposing replies. At a split
    # include only branches on which the fixed A continuation can fail.
    def walk(b, p, trail):
        if not moves("o", b):
            return []
        a, _ = observe(b, p)
        if a[0] != a[1]:
            if proof(b, p, "A")[0]:
                return []
            assert proof(b, p, "B")[0]
            return [(trail, a)]
        c = advance("o", b, a[0])
        return [
            hit
            for m in moves("o", c)
            for hit in walk(advance("o", c, m), p + (a[0], m), trail + (a[0], m))
        ]

    return min(walk(b, p, ()), key=lambda x: (len(x[0]), x[0]))


def evaluate(j, inputs, models):
    paths = [p for p, b in inputs]
    records = {}

    def certify(name, kind, m=None, r=None):
        key = digest([kind, m, r, paths])
        dest = out / (key + ".proof.gz")
        if not dest.exists():
            seq = [proof(b, p, kind, m, r) for p, b in inputs]
            write(dest, seq)
        seq = load(dest)
        data = "".join(
            bytes(p).hex() + " " + z[1] + "\n" for p, z in zip(paths, seq, strict=True)
        )
        verified = subprocess.check_output(["work/f2/verify-o"], input=data, text=True)
        assert list(map(int, verified.split())) == [z[0] for z in seq]
        records[name] = dict(
            key=key,
            wins=[i for i, z in enumerate(seq) if z[0]],
            releases=sum(z[2] for z in seq),
        )
        return set(records[name]["wins"])

    a = certify("A", "A")
    b = certify("B", "B")
    signals = []
    rng = Random(9664010 + j)
    for i, (p, board) in enumerate(inputs):
        moveset, x = observe(board, p)
        y = pair("o", board, p, rng)
        assert (i not in a or min(y[::2]) == 1) and (i not in b or min(y[1::2]) == 1)
        signals.append(
            dict(
                moves=moveset,
                x=x,
                y=y,
                split=earliest(board, p) if i in b - a else None,
            )
        )
    predictions = {}
    for h in range(6):
        by = {k.split("-")[1]: v for k, v in models.items() if k.startswith(f"{h}-")}
        for name in ("relative", "alarm", "repair", "neutral", "strict"):
            ids = {
                i
                for i, s in enumerate(signals)
                if (name not in ("neutral", "strict") or s["moves"][0] != s["moves"][1])
                and candidate(by[name], s["x"])
            }
            predictions[name + str(h)] = sorted(ids)
        for method in (
            "strict",
            "neutral",
            "renew",
            "two",
            "release",
            "reverse",
            "commit",
            "repairs",
        ):
            m = (
                by[method]
                if method in ("neutral", "strict")
                else by["repair" if method == "repairs" else "relative"]
            )
            winners = certify(
                method + str(h),
                method,
                m,
                by.get(method) if method in ("release", "reverse") else None,
            )
            if method in ("commit", "repairs"):
                chosen = set(
                    predictions[
                        ("relative" if method == "commit" else "repair") + str(h)
                    ]
                )
                assert winners == (a - chosen) | (b & chosen)
        print("panel", j, "history", h, "verified")
    # Separate minimax diagnosis only after every trajectory has been evaluated.
    data = "".join("solve " + bytes(p).hex() + "\n" for p in paths)
    verdicts = subprocess.check_output(
        ["work/cup/audit"], input=data, text=True
    ).splitlines()
    for s, v in zip(signals, verdicts, strict=True):
        s["optimal"] = dict(zip(v.split()[::2], map(int, v.split()[1::2])))
    write(
        out / f"panel{j}.gz",
        dict(paths=paths, signals=signals, models=records, predictions=predictions),
    )


if __name__ == "__main__":
    models = sealed()
    seen = heldout()
    for j in range(2):
        rng = Random(9664000 + j)
        inputs = [fresh(rng, seen, 54) for _ in range(512)]
        write(out / f"roots{j}.json", [p for p, b in inputs])
        evaluate(j, inputs, models)
