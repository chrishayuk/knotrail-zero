"""Secondary study. No competitive observations until the new lock exists."""

from data import put, read, sha
from follow import path, dst, lab, rows, targets
from examine import samples, play, prove, predict
from ablate import recover
import sys
from replay import board
from functools import lru_cache
from panel import options, apply
from score import move


def verify():
    d = read(dst / "freeze.json")
    assert len(d) == 36 * 19 + 1
    for name, digest in d.items():
        assert sha((dst / name).read_bytes()) == digest


def panels():
    used = {
        tuple(map(int, line.split()))
        for line in (lab / "all-avoid").read_text().splitlines()
    }
    put(dst / "end.json.gz", samples(True, 1024, 62004001, used))
    for k in range(36):
        put(dst / f"o-{k}.gz", samples(False, 128, 62003001 + k, used))


def evaluate(k):
    items = {
        f"{m}.{i}": s["terms"] for m in targets for i, s in enumerate(read(path(k, m)))
    }
    keys = ["A.0", "B.0"] + [m + ".2" for m in targets] + ["A.10", "P.10", "S.1"]
    f = lab / f"assess-{k}.json"
    if f.exists():
        return
    pred = predict(k, items, dst, rows(k, "sealed"))
    proof = prove(k, items, dst)
    match = play(k, items, dst, read(dst / f"o-{k}.gz"), keys, 62010001 + 256 * k)
    put(f, dict(pred=pred, proof=proof, games=match))
    print(k, match, flush=True)


def validate(dst=dst, count=36):
    truth = []
    for row in read(dst / "end.json.gz"):
        b, c = board(row)
        truth.append({m: move(b, c, m) for m in options(b, c)})
    for k in range(count):
        for t, (a, z) in zip(truth, read(dst / f"proof-{k}.gz")["rows"], strict=True):
            assert dict(zip(a[::2], a[1::2])) == t
            assert all(-1 <= v <= t[m] <= 1 for m, v in zip(z[::2], z[1::2]))
    matches(dst, count)


def matches(dst, count, roots=None):
    if roots is None:
        roots = dst
    d = {}
    for k in range(count):
        bases = [board(r) for r in read(roots / f"o-{k}.gz")]

        @lru_cache(None)
        def finish(i, s):
            b, c = bases[i]
            assert c == "B"
            b = list(b)
            for j, m in enumerate(bytes.fromhex(s)):
                apply(b, "BW"[j % 2], m)
            assert not options(b, "W") and not options(b, "B")
            return b.count("B") - b.count("W")

        games = read(dst / f"games-{k}.gz")
        assert len(games["rows"]) == 256
        d[str(k)] = {
            m: [
                finish(i // 2, row[j]) * (-1) ** (i % 2)
                for i, row in enumerate(games["rows"])
            ]
            for j, m in enumerate(games["names"])
        }
        finish.cache_clear()
        print("verified", k, flush=True)
    put(dst / "margins.json.gz", d)


if __name__ == "__main__":
    verify()
    if "pops" in sys.argv:
        panels()
    if "exam" in sys.argv:
        for k in range(36):
            evaluate(k)
        if not (dst / "assessment-costs.json").exists():
            put(
                dst / "assessment-costs.json",
                {str(k): read(lab / f"assess-{k}.json") for k in range(36)},
            )
    if "validate" in sys.argv:
        validate()
    if "cut" in sys.argv:
        put(dst / "edge.json.gz", {str(k): recover(k, True, True) for k in range(36)})
    if "restore" in sys.argv:
        for k in [0, 18]:
            assert read(dst / "edge.json.gz")[str(k)] == recover(k, False, True)
