"""Post-freeze outcomes evaluator. No coefficients are fitted here."""

from matches import (
    sealed,
    call,
    names,
    export,
    rows,
    state,
    replay,
    prev,
    policy,
    value,
    table,
    interval,
    store,
)
from shared_v import load
from streams import generate
from fetch import raw
from compare import sym
import numpy as np
import gzip
import json


def position(p):
    return state(*replay(8, [x if x < 64 else -1 for x in bytes.fromhex(p)]))


def panel():
    blocked = set()
    for k in range(6):
        for row in rows(k):
            a, b = map(int, row.split()[2:4])
            if (a | b).bit_count() == 58:
                blocked.add(sym(a, b))
    for tag in ("fresh", "shift"):
        for row in gzip.open(prev / (tag + ".gz"), "rt"):
            blocked.add(sym(*position(row.split()[0])))
    for tag in ("758453", "758454"):
        for row in load(prev / ("stress-" + tag + ".gz")):
            blocked.add(sym(*position(row[0])))
    for label, n, shift, seed in (
        ("random", 4096, False, 789081),
        ("shift", 2048, True, 789082),
    ):
        data = list(generate(seed, n, shift))
        boards = [r[:2] for r in data]
        symkeys = {sym(*b) for b in boards}
        assert len(symkeys) == n and blocked.isdisjoint(symkeys)
        blocked.update(symkeys)
        resp = value.archive.call("inspect", raw(boards)).decode().splitlines()
        scores = []
        for line in resp:
            z = list(map(int, line.split()))
            scores.append(dict(zip(z[::2], z[1::2], strict=True)))
        assert len(scores) == n
        store(
            "solved-" + label + ".gz",
            gzip.compress(
                "".join(
                    p + " " + s.strip() + "\n"
                    for (_, _, p), s in zip(data, resp, strict=True)
                ).encode(),
                mtime=0,
            ),
        )
        yield label, boards, scores


def main():
    sealed()
    diagnostics = []
    tests = []
    for label, boards, truth in panel():
        best = np.array([max(r.values()) for r in truth])
        seen = {}
        for k in range(6):
            export(k)
            lines = call(k, "pick", boards)
            moves = np.array(
                [list(map(int, offset.split())) for offset in lines], np.uint8
            ).T
            old = np.concatenate(
                [
                    policy(boards[i : i + 256], k % 3)[0]
                    for i in range(0, len(boards), 256)
                ]
            )
            votes = dict(zip(names, moves, strict=True))
            votes["value"] = old
            store(
                f"votes-{label}-{k}.gz",
                gzip.compress(
                    json.dumps(
                        {n: v.astype("u1").tobytes().hex() for n, v in votes.items()},
                        sort_keys=True,
                    ).encode(),
                    mtime=0,
                ),
            )
            achieved = {
                n: np.array([t[p] for t, p in zip(truth, v, strict=True)])
                for n, v in votes.items()
            }
            for n, choices in [
                ("repeat-or-review", ["repeat", "review"]),
                ("swap-or-review", ["swap", "review"]),
                ("review-or-witness", ["review", "witness"]),
                ("all", names),
            ]:
                achieved[n] = np.maximum.reduce([achieved[x] for x in choices])
            for arm, v in achieved.items():
                for ref in [
                    "parent",
                    "repeat",
                    "review",
                    "ordinary",
                    "witness",
                    "value",
                ]:
                    x = achieved[ref]
                    changed = (
                        int((votes[ref] != votes[arm]).sum()) if arm in votes else ""
                    )
                    diagnostics.append(
                        [
                            label,
                            k,
                            arm,
                            ref,
                            len(v),
                            int((v == best).sum()),
                            changed,
                            int(((v == best) & (x != best)).sum()),
                            int(((v != best) & (x == best)).sum()),
                            int((v > x).sum()),
                            int((v < x).sum()),
                        ]
                    )
                    seen.setdefault((k // 3, arm, ref), []).append(
                        (v == best).astype(int) - (x == best)
                    )
        for key, vec in seen.items():
            tests.append([label, *key, len(best), *interval(np.stack(vec).mean(0))])
        print("exact", label, len(boards), flush=True)
    table(
        "external.csv",
        "family fit arm ref n correct changed fixed spoiled wdl_gained wdl_lost",
        diagnostics,
    )
    table("extern-paired.csv", "family cohort arm ref boards delta lower upper", tests)


if __name__ == "__main__":
    main()
