"""Post-freeze examination of the three qualification procedures."""

from data import read, put, sha, key as canonical, w
from follow import dst, lab
from qualify_offline import dest, modes, points
from examine import samples, play, prove
from measure import check, interval
from confirm import validate
from outcomes import payoff
from ledger import emit, cpu
from statistics import mean
import sys


def panels():
    marks = {
        tuple(map(int, s.split())) for s in (lab / "all-avoid").read_text().splitlines()
    }
    for stem in ["end.json"] + [f"o-{k}" for k in range(36)]:
        for _, a, b in read(dst / f"{stem}.gz"):
            marks.add(canonical(a, b))
    put(dest / "end.json.gz", samples(True, 1024, 63001001, marks))
    for k in range(12):
        put(dest / f"o-{k}.gz", samples(False, 128, 63002001 + k, marks))


def examine(k):
    f = w / f"gate-exam-{k}.json"
    if f.exists():
        return
    bank = {
        f"{m}.{i}": stage["terms"]
        for m in modes
        for i, stage in enumerate(read(dest / f"{k}-{m}.gz"))
    }
    assert bank["I.0"] == bank["W.0"] == bank["H.0"]
    keys = ["I.0", "I.10", "W.10", "H.10"]
    z = prove(k, bank, dest)
    perf = play(k, bank, dest, read(dest / f"o-{k}.gz"), keys, 63010001 + k * 256)
    put(f, dict(games=perf, proof=z))
    print(k, z, perf, flush=True)


def trajectory():
    records = []
    costs = read(dest / "costs.json.gz")
    margins = read(dest / "margins.json.gz")
    for k in range(12):
        proof = check(k, folder="continuation/")
        for m in modes:
            old = read(dest / f"{k}-{m}.gz")
            accepted = 0
            for i, r in enumerate(old):
                name = f"{m}.{i}"
                accuracy, states, _ = proof[name]
                win = {j for j, s in enumerate(states) if s}
                private = {j for j, s in enumerate(r["outcomes"]) if s == "2"}
                if i == 0:
                    earlier = private
                    initial = seen = last = win
                accepted += int(i > 0 and r["selected"] != 99)
                now = dict(
                    k=k,
                    arm=m,
                    cycle=i,
                    accepts=accepted,
                    private_uct_CE=r["loss"] / 1e12,
                    private_score=points(r["outcomes"]) / 512,
                    private_original=len(earlier),
                    private_held=len(earlier & private),
                    external_accuracy=mean(accuracy),
                    held=len(initial & win),
                    lost_now=len(last - win),
                    recovered=len((win - last) & seen),
                    first=len(win - seen),
                    current=len(win),
                    retention=len(initial & win) / len(initial),
                    net=len(win) - len(initial),
                    uct=mean(payoff(margins[str(k)]["I.0" if i == 0 else name]))
                    if i in (0, 10)
                    else "",
                    native_cpu=cpu(dict(costs[f"{k}-{m}"], assembly=0), i),
                )
                records.append(now)
                last = win
                seen = seen | win
    emit(dest / "trajectory.csv", records)
    stats = {}

    def take(m, i):
        return [r for r in records if r["arm"] == m and r["cycle"] == i]

    init = take("I", 0)
    base = take("I", 10)
    for m in modes:
        last = take(m, 10)
        diff = {}
        for key in [
            "accepts",
            "private_score",
            "private_uct_CE",
            "external_accuracy",
            "held",
            "current",
            "retention",
            "net",
            "uct",
            "native_cpu",
        ]:
            diff[key] = {
                "mean": mean(r[key] for r in last),
                "over_initial": interval([r[key] - s[key] for r, s in zip(last, init)]),
                "over_I": interval([r[key] - s[key] for r, s in zip(last, base)]),
            }
        matched = []
        for r in last:
            alt = next(
                (
                    s
                    for s in records
                    if s["arm"] == "I"
                    and s["k"] == r["k"]
                    and s["accepts"] == r["accepts"]
                ),
                None,
            )
            if alt:
                matched.append(
                    [
                        r["k"],
                        alt["cycle"],
                        r["accepts"],
                        r["retention"] - alt["retention"],
                        r["current"] - alt["current"],
                    ]
                )
        diff["matched"] = matched
        diff["no_accepts"] = sum(r["accepts"] == 0 for r in last)
        stats[m] = diff
        print(
            m,
            "holds only",
            diff["no_accepts"],
            "mean accepts",
            diff["accepts"]["mean"],
            "retention",
            diff["retention"]["mean"],
            "delta",
            diff["retention"]["over_I"],
            "net",
            diff["net"]["over_initial"],
            "uct",
            diff["uct"]["mean"],
            diff["uct"]["over_I"],
        )
    put(dest / "comparisons.json", stats)


if __name__ == "__main__":
    frozen = read(dest / "freeze.json")
    assert len(frozen) == 36
    for f, h in frozen.items():
        assert sha((dest / f).read_bytes()) == h
    if "exam" in sys.argv:
        panels()
        for k in range(12):
            examine(k)
        if not (dest / "assessment-costs.json").exists():
            put(
                dest / "assessment-costs.json",
                {str(k): read(w / f"gate-exam-{k}.json") for k in range(12)},
            )
        validate(dest, 12)
    trajectory()
