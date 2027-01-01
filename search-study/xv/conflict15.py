"""Frozen simultaneous proposals versus uniform choice among approved alternatives."""

from evidence15 import (
    out,
    work,
    Sample,
    read,
    put,
    evaluate,
    cpu,
    receipt,
    subprocess,
    canonical,
)
from exam15 import reserve, check, fresh
from live15 import run, summary, ci
from audit12 import truth
from build15 import build
from statistics import mean


def sample(s, keys, job, seed):
    f = out / f"clash-{job}.gz"
    if f.exists():
        d = read(f)
        s.include([canonical("c", *r[:2]) for r in d["rows"]])
        return d
    dest = work / "visited-conflict"
    raw = subprocess.check_output(
        [work / "c/conflict", "roots", keys[0], str(seed), "512", s.file, dest, *keys],
        text=True,
    )
    rows = [[int(a), int(b), h] for a, b, h in (r.split() for r in raw.splitlines())]
    assert len(rows) == 512
    s.include([canonical("c", *r[:2]) for r in rows])
    data = dict(rows=rows, traces=[evaluate(k, rows) for k in keys])
    put(f, data)
    return data


def judge(d, keys, i):
    offsets = read(out / "offsets.json")
    results = {name: [] for name in ["xiv", "xiii", "calibrated"]}
    for root, traces in zip(d["rows"], zip(*d["traces"], strict=True), strict=True):
        values = truth("c", root)
        a = traces[0][1][0]
        assert all(t[1][0] == a for t in traces)
        assert len({t[1][1] for t in traces} - {a}) >= 2
        for name in results:
            offers = []
            for k, t in zip(keys, traces):
                if not t[0]:
                    continue
                v = t[2][8 if name == "xiii" else 7]
                if name == "calibrated":
                    v += offsets[f"{i}-{k}"]["32"]["offset"]
                if v > 0:
                    offers.append((v, t[1][1]))
            selected = max(offers, key=lambda x: x[0])[1] if offers else a
            alternatives = [values[m] for _, m in offers] or [values[a]]
            results[name].append(
                [
                    len(set(m for _, m in offers)),
                    (values[selected] - values[a]) / 2,
                    (values[selected] - mean(alternatives)) / 2,
                ]
            )
    return results


def main():
    check()
    build("c", conflict=True)
    offers = read(out / "offers.json")
    s = Sample("c")
    reserve(s, offers["add"] + offers["restore"])
    for pat in [
        "exam-*-1*.gz",
        "games-*-*-add.gz",
        "games-*-*-restore.gz",
        "roots-*-*-add.gz",
        "roots-*-*-restore.gz",
    ]:
        for p in sorted(out.glob(pat)):
            s.include([canonical("c", *r[:2]) for r in read(p)["rows"]])
    tables = {}
    for i in range(2):
        pooled = []
        for j, h in enumerate(("102", "103")):
            t = cpu()
            keys = [k for k in offers["restore"] if k.startswith(h)]
            job = f"{i}-{h}-confirm"
            seed = 196000000 + i * 100 + j * 10
            clash = judge(sample(s, keys, job, seed), keys, i)
            pooled.append(clash)
            for m, (kind, n) in enumerate([("roots", 8192), ("games", 4096)]):
                fresh(s, keys[0], kind, n, seed + 1 + m, out / f"{kind}-{job}.gz")
            data = run(job, keys)
            tables[job] = dict(summary=summary(**data), clash=clash)
            print(job, tables[job]["summary"]["policies"]["xiii"], flush=True)
            receipt("follow-" + job, t)
        for name in pooled[0]:
            x = pooled[0][name] + pooled[1][name]
            print(
                i,
                name,
                sum(r[0] > 1 for r in x),
                sum(r[1] for r in x),
                ci([r[2] * 100 for r in x]),
                flush=True,
            )
    put(out / "follow.gz", tables)


if __name__ == "__main__":
    main()
