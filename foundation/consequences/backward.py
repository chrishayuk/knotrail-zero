"""One intervention now, then follow the actual later frozen layers."""

from base import (
    lab,
    dest,
    observe,
    train,
    check_load,
    load,
    write,
    digest,
    candidate,
    exclusion,
    mark,
)
from world import moves, advance, outcome
from collect import fresh
from evidence import direct
from random import Random


def features(a, x, old):
    parts = (x[3:9], x[9:])
    return [old, int(a[0] == a[1]), x[1], *parts[old], *parts[1 - old]]


def follow(b, p, policy, suffix, other, tape):
    rng = Random(tape)
    turn = 1
    step = -1
    while legal := moves("o", b):
        if legal == (64,):
            m = 64
        elif turn < 0:
            m = direct("o", b, p, other) if other < 2 else rng.choice(legal)
        else:
            a, x = observe(b, p)
            if 0 <= step < len(suffix):
                policy ^= candidate(suffix[step], features(a, x, policy))
            m = a[policy]
            step += 1
        b = advance("o", b, m)
        p += (m,)
        turn = -turn
    return turn * outcome("o", b)


def batch(h, stage, suffix, seen):
    rng = Random(352500 + 10 * h + stage)
    rows = []
    for i in range(768):
        p, b = fresh(rng, seen, [54, 56, 57 + i % 2][stage])
        cur = 1 if stage == 0 else rng.randrange(2)
        a, x = observe(b, p)
        opts = [cur, 1 - cur]
        y = []
        z = []
        tapes = []
        for other in range(6):
            tape = rng.getrandbits(64)
            tapes.append(tape)
            y.extend(follow(b, p, k, [], other, tape) for k in opts)
            if suffix:
                z.extend(follow(b, p, k, suffix, other, tape) for k in opts)
        rows.append(
            dict(
                id=bytes(p).hex(),
                actions=opts,
                features=features(a, x, cur),
                offers=a,
                fixed=y,
                future=z if suffix else y,
                tapes=tapes,
            )
        )
    return rows


def instruction(rows, mode):
    return [
        dict(id=r["id"], features=r["features"], actions=r["actions"], outcomes=r[mode])
        for r in rows
    ]


if __name__ == "__main__":
    seen = exclusion()
    receipts = {}
    allrows = {}
    for h in range(6):
        suffix = []
        for stage in [2, 1, 0]:
            check_load()
            path = lab / f"examples-{h}-{stage}.gz"
            pin = digest(suffix)
            if not path.exists():
                write(path, dict(pin=pin, rows=batch(h, stage, suffix, seen.copy())))
            saved = load(path)
            assert saved["pin"] == pin
            rows = saved["rows"]
            for r in rows:
                mark(seen, bytes.fromhex(r["id"]), True)
            allrows[f"{h}-{stage}"] = saved
            for mode in ["fixed", "future"]:
                if stage == 2 and mode == "future":
                    fit = receipts[f"{h}-fixed2"]
                else:
                    fit = train("o", h, mode + str(stage), instruction(rows, mode))
                receipts[f"{h}-{mode}{stage}"] = fit
            suffix.insert(0, fit["model"])
            print(
                h,
                stage,
                sum(r["fixed"] != r["future"] for r in rows),
                "changed lesson outcomes",
            )
    write(dest / "lessons.gz", allrows)
    write(dest / "programs.gz", receipts)
    write(dest / "seal.json", {k: digest(v) for k, v in receipts.items()})
