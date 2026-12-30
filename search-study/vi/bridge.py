"""Transfer conditions without any source coefficients. All training is offline."""

import struct
import tempfile
import shutil
import sys
import random
from statistics import mean
from pathlib import Path
from data import section, w, out, sha, read, put, key, pack
from economy import home, material, result
from run import parse, tool
from follow import cpu
from examine import samples, play, prove, batch
from confirm import validate
from outcomes import payoff
from measure import check, interval
from ledger import cpu as cost

folder = out / "bridge"
lab = w / "bridge"
for d in (folder, lab):
    d.mkdir(exist_ok=True)
arms = ["reuse", "flat", "sham"]


def task(h, arm):
    old = read(out / f"run-{(h + 1) % 12}-D-32.json.gz")[-1]["terms"]
    assert len(old) < 255
    pairs = {}
    for gated in [True, False]:
        for _, a, b, g, _, _ in reversed(old):
            if (g >= 0) == gated and len(pairs) < 32:
                pairs.setdefault((a, b), g)
    rng = random.Random(66000101 + h)
    gates = [
        -1
        if arm == "flat" or g < 0
        else rng.randrange(len(old))
        if arm == "sham"
        else g
        for g in pairs.values()
    ]
    activations = b"".join(struct.pack("<iiii", a, b, g, 0) for _, a, b, g, _, _ in old)
    raw = material(36 + h, "A")[0]
    assert raw[-12:] == bytes(12)
    return (
        raw[:-12]
        + section(bytes(v for pair in pairs for v in pair))
        + section(bytes(g + 1 for g in gates))
        + section(activations),
        list(pairs),
        gates,
    )


def fit(h, arm):
    start = cpu()
    raw, pairs, gates = task(h, arm)
    met = dict(assembly=cpu() - start, cycle=[])
    with tempfile.TemporaryDirectory(dir=lab) as d:
        root = Path(d)
        shutil.copy2(w / "reuse", root / "learn")
        (root / "input").write_bytes(raw)
        _, build = tool(root, "vi-init", "state", "P", "input")
        (root / "input").unlink()
        text, load = tool(root, "vi-show", "state")
        hist = parse(text)
        met["init"] = [build, load]
        assert hist[0]["digest"] == read(result / f"{36 + h}-A.gz")[0]["digest"]
        expected = dict(zip(pairs, gates, strict=True))
        for _ in range(2):
            assert {f.name for f in root.iterdir()} == {"state", "learn"}
            text, use = tool(root, "vi-step", "state", 1)
            row = parse(text)[0]
            assert row["n"] == 64
            assert all(g == expected.get((a, b), -1) for a, b, g, _ in row["offer"])
            assert row["terms"][: len(hist[-1]["terms"])] == hist[-1]["terms"]
            hist.append(row)
            met["cycle"].append([*use, (root / "state").stat().st_size])
        # Verify every development score and mask, without assessment labels.
        lines = sum(
            [
                (home / f"{h + 36}-{group}.txt").read_bytes().splitlines()
                for group in ("teach", "check")
            ],
            [],
        )
        (root / "probe").write_bytes(pack(h + 1, lines))
        tool(root, "vi-check", "state", "probe", "answer")
        v, _ = batch(
            h,
            {arm: hist[-1]["terms"]},
            "scores",
            [r.split()[2:4] for r in map(bytes.decode, lines)],
        )
        data = [list(map(int, t.split())) for t in v]
        packed = b"".join(struct.pack("<i", i) for t in data for i in t[1:]) + b"".join(
            struct.pack("<Q", t[0]) for t in data
        )
        assert packed == (root / "answer").read_bytes()
        put(
            folder / f"{h}-{arm}.gz",
            dict(
                history=hist,
                source=(h + 1) % 12,
                pairs=pairs,
                gates=gates,
                digest=sha(packed),
                input=sha(raw),
                scores=sum(len(t) - 1 for t in data),
            ),
        )
        return met


def lock():
    record = {}
    timings = []
    for h in range(12):
        stats = {}
        for arm in arms:
            f = folder / f"{h}-{arm}.gz"
            run = lab / f"{h}-{arm}.json"
            if not (f.exists() and run.exists()):
                put(run, fit(h, arm))
            stats[arm] = read(run)
            record[f.name] = sha(f.read_bytes())
        for arm in ["A", "S"]:
            f = result / f"{h + 36}-{arm}.gz"
            record["payback/" + f.name] = sha(f.read_bytes())
        timings.append(stats)
        print("frozen", h, flush=True)
    put(folder / "freeze.json", record)
    if not (folder / "costs.json.gz").exists():
        put(folder / "costs.json.gz", timings)


def assess():
    locked = read(folder / "freeze.json")
    assert len(locked) == 60
    for name, d in locked.items():
        assert sha(((out if "/" in name else folder) / name).read_bytes()) == d
    used = {
        tuple(map(int, r.split())) for r in (home / "avoid").read_text().splitlines()
    }
    for directory, n in [(result, 48), (out / "prefix", 6)]:
        for i in range(n):
            for _, a, b in read(directory / f"o-{i}.gz"):
                used.add(key(a, b))
    for _, a, b in read(out / "prefix/end.json.gz"):
        used.add(key(a, b))
    put(folder / "end.json.gz", samples(True, 1024, 66002001, used))
    for h in range(12):
        roots = samples(False, 128, 66001001 + h, used)
        put(folder / f"o-{h}.gz", roots)
        f = lab / f"exam-{h}.json"
        if f.exists():
            continue
        items = {m: read(folder / f"{h}-{m}.gz")["history"][-1]["terms"] for m in arms}
        for m in ["A", "S"]:
            items[m] = read(result / f"{h + 36}-{m}.gz")[-1]["terms"]
        p = prove(h, items, folder)
        g = play(h, items, folder, roots, list(items), 66010001 + 256 * h)
        put(f, dict(proof=p, games=g))
        print("exam", h, flush=True)
    if not (folder / "assessment-costs.json").exists():
        put(
            folder / "assessment-costs.json",
            [read(lab / f"exam-{h}.json") for h in range(12)],
        )
    validate(folder, 12)


def report():
    d = read(folder / "margins.json.gz")
    costs = read(folder / "costs.json.gz")
    rows = []
    for h in range(12):
        proof = check(h, folder="bridge/")
        row = {}
        for m in arms + ["A", "S"]:
            acc, forced, _ = proof[m]
            v = dict(
                uct=mean(payoff(d[str(h)][m])), wins=sum(forced), accuracy=mean(acc)
            )
            if m in arms:
                history = read(folder / f"{h}-{m}.gz")
                ts = history["history"]
                new = ts[-1]["terms"][len(ts[0]["terms"]) :]
                v.update(
                    cpu=cost(costs[h][m]),
                    gated=sum(t[3] >= 0 for t in new),
                    active=len(new),
                    offered=sum(g >= 0 for g in history["gates"]),
                    parity=history["scores"],
                    disk=costs[h][m]["cycle"][-1][-1],
                )
            row[m] = v
        rows.append(row)
    for m in rows[0]:
        print(m, {k: round(mean(r[m][k] for r in rows), 5) for k in rows[0][m]})
        if m != "reuse":
            print(
                "reuse minus",
                m,
                interval([r["reuse"]["uct"] - r[m]["uct"] for r in rows], 100),
            )
    put(folder / "analysis.json", rows)


if __name__ == "__main__":
    if "fit" in sys.argv:
        lock()
    if "exam" in sys.argv:
        assess()
    if "report" in sys.argv:
        report()
