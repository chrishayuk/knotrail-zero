"""Lifetime ledger and evaluation of fixed library reuse across new streams."""

from data import put, read, sha
from follow import dst
from economy import result, home, players
from confirm import matches
from outcomes import compare, payoff
from examine import play, samples
from ledger import cpu, emit
from statistics import mean
from measure import interval
import sys


def verify():
    locked = read(result / "freeze.json")
    assert len(locked) == 48 * 8 + 2
    for filename, d in locked.items():
        f = (
            dst / "h0-prior.gz"
            if filename == "donor"
            else dst / "h0-placebo.gz"
            if filename == "placebo"
            else result / filename
        )
        assert sha(f.read_bytes()) == d


def evaluate():
    used = {
        tuple(map(int, s.split())) for s in (home / "avoid").read_text().splitlines()
    }
    for k in range(48):
        f = result / f"o-{k}.gz"
        openings = samples(False, 128, 64004001 + k, used)
        put(f, openings)
        cost = home / f"match-{k}.json"
        if cost.exists():
            continue
        bank = {m: read(result / f"{k}-{m}.gz")[-1]["terms"] for m in players}
        bank["S1"] = read(result / f"{k}-S.gz")[1]["terms"]
        bank["original"] = []
        usage = play(k, bank, result, openings, list(bank), 64010001 + k * 256)
        put(cost, usage)
        print(k, usage, flush=True)
    if not (result / "assessment-costs.json").exists():
        put(
            result / "assessment-costs.json",
            [read(home / f"match-{k}.json") for k in range(48)],
        )
    matches(result, 48)


def report():
    scores = read(result / "margins.json.gz")
    cost = read(result / "costs.json.gz")
    old = read(dst / "costs.json.gz")
    source = old["past-0.gz"]["cpu"]
    prior = cpu(old["h0-prior.gz"])
    placebo = cpu(old["h0-placebo.gz"])
    res = {}
    ledger = []

    def panel(m):
        return [payoff(scores[str(i)][m]) for i in range(48)]

    for m in [*players, "S1", "original"]:
        upstream = (
            source + (placebo if m == "Q14" else prior)
            if m in ["F", "F14", "Q14"]
            else 0
        )
        balance = upstream
        perf = panel(m)
        acquisition = 0
        for k in range(48):
            teacher = cost[f"teacher-{k}"]
            fit = cost[f"{k}-" + ("S" if m == "S1" else "A" if m == "original" else m)]
            i = 1 if m == "S1" else 0 if m == "original" else 2
            seconds = cpu(fit, i) if i else 0
            acquisition += seconds
            balance += seconds + (teacher["cpu"] if i else 0)
            record = read(
                result
                / (
                    str(k)
                    + "-"
                    + ("S" if m == "S1" else "A" if m == "original" else m)
                    + ".gz"
                )
            )[i]
            ledger.append(
                dict(
                    k=k,
                    base=(k + 1) % 3,
                    arm=m,
                    teacher=teacher["budget"],
                    teaching=fit["teaching"] if i else 0,
                    private=fit["private"] if i else 0,
                    teacher_cpu=teacher["cpu"] if i else 0,
                    offers=(1056 if m in ("S", "S1") else 64) * i,
                    screen_offers=2112 if m == "G" else 0,
                    screen_rows=sum(fit["screen"]),
                    actions=fit["actions"] if i else 0,
                    terms=len(record["terms"]),
                    pin=record["pin"],
                    cpu=round(seconds, 6),
                    lifetime=round(balance, 6),
                    uct=mean(perf[k]),
                )
            )
        res[m] = dict(
            total=balance,
            setup=upstream,
            fit_cpu=acquisition,
            mean_fit=acquisition / 48,
            uct=interval(list(map(mean, perf)), 100),
        )
        print(
            m,
            round(balance, 3),
            round(upstream, 3),
            round(acquisition, 3),
            res[m]["uct"],
        )
    for a, b in [
        ("F", "A"),
        ("F", "S"),
        ("F", "G"),
        ("F", "S1"),
        ("F", "R"),
        ("F", "F14"),
        ("F14", "Q14"),
        ("Q14", "A"),
    ]:
        x, y = panel(a), panel(b)
        z = [compare(x[:24], y[:24]), compare(x[24:], y[24:]), compare(x, y)]
        res[a + "-" + b] = z
        print(a, b, *[data["learner_panel"] for data in z])
    emit(result / "ledger.csv", ledger)
    put(result / "comparison.json", res)


if __name__ == "__main__":
    verify()
    if "exam" in sys.argv:
        evaluate()
    report()
