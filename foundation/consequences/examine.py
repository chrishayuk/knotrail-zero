"""Prove both forced initial choices with each frozen sequence of later decisions."""

from base import (
    check_load,
    digest,
    load,
    write,
    candidate,
    exclusion,
    mark,
    dest,
    observe,
    prior,
)
from backward import features
from collect import fresh
from world import moves, advance, outcome, replay
from random import Random
import subprocess


def solve(roots, fits):
    paths = [p for p, b in roots]
    traces = {}
    proofs = {}
    plans = {}

    def see(b, p):
        k = bytes(p).hex()
        if k not in traces:
            traces[k] = observe(b, p)
        return traces[k]

    def certify(first, suffix):
        k = digest([first, suffix])
        if k in proofs:
            return k

        def visit(b, p, side, policy, stage):
            legal = moves("o", b)
            if not legal:
                return outcome("o", b) == side
            if side < 0:
                return all(
                    visit(advance("o", b, m), p + (m,), 1, policy, stage) for m in legal
                )
            a, x = see(b, p)
            if x is not None:
                if 1 <= stage <= len(suffix):
                    policy ^= candidate(suffix[stage - 1], features(a, x, policy))
                stage += 1
            m = a[policy]
            stream.append(m)
            return visit(advance("o", b, m), p + (m,), -1, policy, stage)

        seq = []
        for p, b in roots:
            stream = []
            val = visit(b, p, 1, first, 0)
            seq.append([int(val), bytes(stream).hex()])
        lines = "".join(
            bytes(p).hex() + " " + v[1] + "\n" for p, v in zip(paths, seq, strict=True)
        )
        assert list(
            map(
                int,
                subprocess.check_output(
                    ["work/f2/verify-o"], input=lines, text=True
                ).split(),
            )
        ) == [v[0] for v in seq]
        proofs[k] = seq
        return k

    fixed = [certify(z, []) for z in (0, 1)]
    for h in range(6):
        check_load()
        for mode in ["fixed", "future"]:
            models = [fits[f"{h}-{mode}{s}"]["model"] for s in range(3)]
            # Layer 2 is learnt first. The untrained earlier slots retain B.
            suffix = [{"entries": []}, models[2]]
            late = certify(1, suffix)
            pair = [certify(z, models[1:]) for z in (0, 1)]
            initial = []
            for p, b in roots:
                a, x = see(b, p)
                initial.append(1 ^ candidate(models[0], features(a, x, 1)))
            plans[f"{h}-{mode}"] = dict(late=late, pair=pair, initial=initial)
    return dict(
        paths=paths, standalone=fixed, plans=plans, proofs=proofs, observations=traces
    )


if __name__ == "__main__":
    fits = load(dest / "programs.gz")
    assert len(fits) == 36 and load(dest / "seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    seen = exclusion()
    for batch in load(dest / "lessons.gz").values():
        for r in batch["rows"]:
            mark(seen, bytes.fromhex(r["id"]), True)
    for j in range(2):
        rng = Random(352771 + j)
        roots = [fresh(rng, seen, 54) for _ in range(512)]
        file = dest / f"exam{j}.gz"
        if not file.exists():
            write(file, solve(roots, fits))
        print("exam", j, len(load(file)["proofs"]) * 512, "forced policy streams")
    p = tuple(load(prior / "o0.gz")["paths"][194])
    write(dest / "historical.gz", solve([(p, replay("o", p))], fits))
