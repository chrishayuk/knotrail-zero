"""Reopen and replay every qualifying decision. Separate CPU sample with no caching."""

from freeze import *
from examine import rival
from time import process_time_ns
import subprocess


def direct(line, s):
    return lib.direct(*s, 1) if len(moves(s)) > 1 else moves(s)[0]


def measure(models):
    positions = [(r[0], replay(pack(r[0]))) for r in read(R / "compare.gz")[:3072]]
    log = []
    for h, player in enumerate(models + [direct]):
        begin = process_time_ns()
        moves_all = [player(line, s) for line, s in positions]
        elapsed = process_time_ns() - begin
        assert all(m in moves(s) for m, (_, s) in zip(moves_all, positions))
        log.append(
            dict(
                id=h,
                decisions=len(positions),
                nanoseconds=elapsed,
                choices=digest(moves_all),
            )
        )
    print(
        "microseconds per call",
        [round(row["nanoseconds"] / row["decisions"] / 1000, 2) for row in log],
        flush=True,
    )
    save(U / "time.json", log)


if __name__ == "__main__":
    import private

    private.base = lambda s: direct(None, s)
    bank = [frozen(h) for h in range(6)]
    measure(bank)
    with rival() as net:
        for label in ["hold", "native"]:
            result = read(R / f"{label}.gz")
            foe = (
                direct
                if label == "hold"
                else lambda line, s: max(moves(s), key=net(line).__getitem__)
            )
            for i, f in enumerate(bank + [direct]):
                assert games(result["roots"], f, foe) == result["games"][i]
                print(label, i, "512 games exact", flush=True)
