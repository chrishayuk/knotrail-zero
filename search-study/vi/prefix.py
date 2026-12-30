"""Promote recurring feature identifiers through ten separate learning problems."""

from collections import Counter
import tempfile
import sys
import gzip
from pathlib import Path
from data import w, out, read, put, sha, freeze, section
from economy import material, result
from follow import cpu, payload, path
from run import prepare, parse, tool

lab = w / "prefix"
folder = out / "prefix"
lab.mkdir(exist_ok=True)
folder.mkdir(exist_ok=True)


def addresses(history):
    counter = Counter()
    for run in history:
        for p in dict.fromkeys(tuple(t[1:3]) for t in run["states"][2]["terms"]):
            counter[p] += 1
    return [list(v) for v, c in counter.most_common(32)]


def baseline(i, m="A"):
    f = path(i, m) if i < 36 else result / f"{i - 36}-{m}.gz"
    return read(f)[:3]


def learn(i, prior, role, root):
    start = cpu()
    raw = payload(i, "A")[0] if i < 36 else material(i - 36, "A")[0]
    assert raw[-12:] == bytes(12)
    raw = raw[:-12] + section(bytes(a for pair in prior for a in pair)) + bytes(8)
    assembly = cpu() - start
    init, setup = prepare(root, raw, "P")
    reference = baseline(i)
    assert init["digest"] == reference[0]["digest"] and not init["terms"]
    trace = [init]
    profile = []
    for j in (1, 2):
        assert {f.name for f in root.iterdir()} == {"state", "learn"}
        text, spent = tool(root, "vi-step", "state", 1)
        row = parse(text)[0]
        assert row["n"] == 64 and row["loss"] <= trace[-1]["loss"]
        if not prior:
            assert all(
                row[q] == reference[j][q]
                for q in ("digest", "offer", "terms", "loss", "selected")
            )
        trace.append(row)
        profile.append([*spent, (root / "state").stat().st_size])
    meta = dict(assembly=assembly, init=setup, cycle=profile)
    return dict(role=role, task=i, addresses=prior, states=trace, input=sha(raw)), meta


def fit(h):
    trace = {}
    times = {}
    main = []
    control = []
    target = 60 + h

    def task(i, mem, name):
        with tempfile.TemporaryDirectory(dir=lab) as d:
            root = Path(d)
            trace[name], times[name] = learn(i, addresses(mem), name, root)
            if h == 0 and name == "lesson10" and not (folder / "lesson10.gz").exists():
                freeze(
                    folder / "lesson10.gz",
                    gzip.compress((root / "state").read_bytes(), mtime=0),
                )
            return trace[name]

    for j in range(11):
        task(target, main, "fork" + str(j))
        if j == 10:
            break
        i = 6 * j + (h + j) % 6
        main.append(task(i, main, "lesson" + str(j + 1)))
        control.append(dict(states=baseline(i)))
    task(target, control, "ordinary")
    put(folder / f"lineage-{h}.gz", trace)
    if not (lab / f"cost-{h}.json").exists():
        put(lab / f"cost-{h}.json", times)
    print(
        "lineage",
        h,
        "addresses",
        [len(trace["fork" + str(j)]["addresses"]) for j in range(11)],
        flush=True,
    )


def restore():
    # Fetch only a graph, clone it into an empty folder and read the acquired
    # addresses, including the ordered identifiers of the tenth task.
    with tempfile.TemporaryDirectory(dir=lab) as d:
        import shutil

        root = Path(d)
        shutil.copy2(w / "learn", root / "learn")
        (root / "state").write_bytes(
            gzip.decompress((folder / "lesson10.gz").read_bytes())
        )
        observed = parse(tool(root, "vi-show", "state")[0])[0]
        seq = read(folder / "lineage-0.gz")
        expected = seq["lesson10"]["states"][-1]
        (root / "replay").mkdir()
        assert all(observed[f] == expected[f] for f in observed)
        assert seq["fork10"]["addresses"] == addresses(
            [seq[f"lesson{i}"] for i in range(1, 11)]
        )
        assert (
            learn(60, seq["fork10"]["addresses"], "fork10", root / "replay")[0]
            == seq["fork10"]
        )


if __name__ == "__main__":
    if "fit" in sys.argv:
        for h in range(6):
            fit(h)
        put(
            folder / "freeze.json",
            {f.name: sha(f.read_bytes()) for f in sorted(folder.glob("lineage-*.gz"))},
        )
        if not (folder / "costs.json.gz").exists():
            put(
                folder / "costs.json.gz",
                [read(lab / f"cost-{h}.json") for h in range(6)],
            )
    if "restore" in sys.argv:
        restore()
