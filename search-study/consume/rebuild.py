"""Acquire a witness library inside each graph, then acquire fresh consumers."""

from shared_v import res, work, store, digest
from train import call, section
from mine import observations
import numpy as np
from pathlib import Path
import tempfile
import shutil
import json
import sys

arms = ["plain", "site", "link", "chain", "chain-reuse", "chain-sham"]


def evidence(k):
    xy = []
    events = []
    for snapshots in observations(674501 + k):
        # A game may terminate before the scheduled observation. An all-zero
        # column slot has neither discs to claim nor change events to count.
        assert len(snapshots) <= 4
        if len(snapshots) < 4:
            print("inactive slots", k, len(xy) // 4, 4 - len(snapshots), flush=True)
            snapshots = snapshots + [({}, {})] * (4 - len(snapshots))
        for b, moves in snapshots:
            xy.append([sum(1 << i for i, x in b.items() if x == s) for s in (1, -1)])
            events.append(len(moves))
            for a, p in sorted(moves.items()):
                events.extend([a, p])
    a, b = np.array(xy, dtype="<u8").T
    return section(a.tobytes()) + section(b.tobytes()) + section(bytes(events))


def fit(k):
    f = f"survey-{k}"
    db = work / (f + ".sqlite")
    if not db.exists():
        with tempfile.TemporaryDirectory(dir=work) as d:
            st = Path(d) / "repo"
            src = Path(d) / "examples"
            shutil.copyfile(work / f"learning-{k}.sqlite", st)
            src.write_bytes(evidence(k))
            results = call("use-survey", st, src)
            store(f + ".txt", results)
            st.replace(db)
    results = (res / (f + ".txt")).read_text().splitlines()
    print(
        k, [line.split()[2] for line in results if line.startswith("adopt")], flush=True
    )
    for arm in arms:
        name = f"{f}-{arm}"
        if (res / (name + ".json")).exists():
            continue
        trace = call("use-step", db, "learned-" + arm, 6)
        assert trace.splitlines()[0].split()[2] == "0"
        rules = call("use-show", db, "learned-" + arm)
        store(name + ".txt", trace)
        store(
            name + ".json",
            json.dumps([list(map(int, line.split())) for line in rules.splitlines()])
            + "\n",
        )
        print(k, arm, trace.splitlines()[-1].split()[4], flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:]:
        fit(int(k))
    if all((res / f"survey-{k}-{a}.json").exists() for k in range(3) for a in arms):
        store(
            "survey-lock.json",
            json.dumps(
                {p.name: digest(p) for p in res.glob("survey-[012]*")}, sort_keys=True
            )
            + "\n",
        )
