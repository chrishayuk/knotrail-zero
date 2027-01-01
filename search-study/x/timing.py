"""All feasible adoption schedules at each realised rate. No test labels."""

from itertools import combinations
from reconstruct import restore
from branches import design, proposal
from inputs import out, lab, read, put, identity, source, sha, cpu

folder = out / "timing"
folder.mkdir(exist_ok=True)


def schedules(n):
    return [
        list(c)
        for c in combinations(range(9), n)
        if all(b - a >= 2 for a, b in zip(c, c[1:]))
    ]


def build(h):
    r = read(out / f"study-{h}.gz")["rounds"]
    return enumerate_paths(h, r, read(out / f"lesson-{h}.gz"), restore(h)["defer10"], 0)


def enumerate_paths(h, r, lessons, expected, shift):
    actual = [
        v["decisions"]["defer"]["take"]
        for v in r
        if v["decisions"]["defer"]["take"] is not None
    ]
    cases = schedules(len(actual))
    assert actual in cases
    initial = source(h)["hist"][-1]["terms"]
    records = {}
    design_cache = {}
    for case in cases:
        current = initial
        for j in case:
            index = identity(current)
            key = f"{j}-{index}"
            if key not in records:
                if index in r[j]["proposals"]:
                    old = r[j]["proposals"][index]
                    records[key] = dict(saved=True, trial=old["trial"])
                else:
                    if j not in design_cache:
                        design_cache[j] = design(h, shift + j, lessons[j])
                    trial, _ = proposal(h, design_cache[j], current)
                    records[key] = dict(
                        saved=False,
                        trial=trial["trial"],
                        receipt={k: v for k, v in trial.items() if k != "trial"},
                    )
            current = records[key]["trial"]["terms"]
        if case == actual:
            assert current == expected
    return dict(actual=actual, cases=cases, records=records)


def models(h, rec, expected=None):
    if expected is None:
        expected = restore(h)["defer10"]
    initial = source(h)["hist"][-1]["terms"]
    items = {}
    assert rec["cases"] == schedules(len(rec["actual"]))
    for k, case in enumerate(rec["cases"]):
        terms = initial
        for j in case:
            terms = rec["records"][f"{j}-{identity(terms)}"]["trial"]["terms"]
        items["time" + str(k)] = terms
    assert items["time" + str(rec["cases"].index(rec["actual"]))] == expected
    return items


if __name__ == "__main__":
    costs = []
    for h in range(12):
        f = lab / f"timing-{h}.json"
        t = cpu()
        if not f.exists():
            data = build(h)
            put(folder / f"path-{h}.gz", data)
            put(f, cpu() - t)
        costs.append(read(f))
        print(h, flush=True)
    if not (folder / "cpu.json").exists():
        put(folder / "cpu.json", costs)
    put(
        folder / "lock.json",
        {f.name: sha(f.read_bytes()) for f in folder.glob("path-*.gz")},
    )
