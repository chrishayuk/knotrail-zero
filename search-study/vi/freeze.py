"""Seal all roles, sample counts and trajectories before opening the examination."""

from data import w, out, put, read, sha, snapshot
from run import ARMS


def paths():
    for k in range(12):
        for m, n in (
            [("source", 36)]
            + [(a, 32) for a in ARMS]
            + [(a, n) for n in (4, 12) for a in "A P B C D S".split()]
        ):
            yield k, m, n, snapshot(k, m, n)


def lock():
    f = read(out / "freeze.json")
    for name, d in f.items():
        assert sha((out / name).read_bytes()) == d


def freeze_all():
    locked = {}
    costs = {}
    for k, m, n, f in paths():
        trace = read(f)
        assert len(trace) == (7 if n == 36 else 11 if n == 32 else 3)
        assert [x["tick"] for x in trace] == list(range(len(trace)))
        for parent, new in zip(trace, trace[1:]):
            assert len(new["offer"]) == 8 and len(new["trials"]) == 3
            best = parent["loss"]
            chosen = 99
            for j, loss, share, hits, pin in new["trials"]:
                if loss < best and (m != "safe" or share >= parent["share"]):
                    best = loss
                    chosen = j
            assert new["loss"] == best and new["selected"] == chosen
            if chosen != 99:
                assert new["pin"] == new["trials"][chosen][-1]
            else:
                assert new["digest"] == parent["digest"]
        locked[f.name] = sha(f.read_bytes())
        costs[f.name] = read(w / (f.stem + ".cost"))
    for k in range(12):
        for group in ["past", "later"]:
            metadata = read(w / f"{group}-{k}.json")
            name = f"{group}-{k}.gz"
            assert sha((out / name).read_bytes()) == metadata["sha"]
            locked[name] = metadata["sha"]
            costs[name] = metadata
        for arms in ["A P S random single", "B C D ungated optim safe"]:
            initial = [read(snapshot(k, m, 32))[0] for m in arms.split()]
            assert len(set(t["digest"] for t in initial)) == 1
            assert len(set(t["loss"] for t in initial)) == 1
        for n in [4, 12, 32]:
            assert (
                read(snapshot(k, "P", n))[0]["digest"]
                == read(snapshot(k, "A", n))[0]["digest"]
            )
    put(out / "freeze.json", locked)
    if not (out / "costs.json.gz").exists():
        put(out / "costs.json.gz", costs)
    print("Frozen", len(locked), sha((out / "freeze.json").read_bytes()), flush=True)


if __name__ == "__main__":
    freeze_all()
