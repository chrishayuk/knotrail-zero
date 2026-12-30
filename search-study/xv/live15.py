"""Search-free authority among concurrent challengers. No quota at inference."""

from evidence15 import work, xiv, read, put, out, cpu, receipt, subprocess, pairs, json
from exam15 import check
import numpy as np

names = ["off", "xiv", "xiii", "gain", "success", "safe", "one", "two", "calibrated"]


def ci(a):
    mu = float(np.mean(a))
    w = 1.962 * float(np.std(a, ddof=1)) / len(a) ** 0.5
    return [mu, mu - w, mu + w]


def jobs():
    offers = read(out / "offers.json")
    for tag in ["add", "restore"]:
        for i in (0, 1):
            for h in ("102", "103"):
                yield f"{i}-{h}-{tag}", [k for k in offers[tag] if k.startswith(h)]


def run(job, keys):
    i = job[0]
    file = out / f"live-{job}.gz"
    if file.exists():
        return read(file)
    cfg = work / "live.cfg"
    params = read(out / "offsets.json")
    lines = []
    for k in keys:
        v = params[f"{i}-{k}"]["32"]
        lines.append(
            " ".join(
                [k] + [str(v[tag]) for tag in ["offset", "safe", "gain", "success"]]
            )
        )
    cfg.write_text("\n".join(lines) + "\n")
    data = {}
    for task in ["roots", "games"]:
        samples = read(out / f"{task}-{job}.gz")["rows"]
        raw = subprocess.check_output(
            [work / "c/live", xiv / "frozen.txt", cfg, task],
            input=pairs(samples),
            text=True,
        )
        data[task] = list(map(json.loads, raw.splitlines()))
        assert len(data[task]) == len(samples)
    put(file, data)
    return data


def summary(roots, games):
    def wins(j):
        return {k for k, r in enumerate(roots) if r[1][j]}

    base = wins(0)
    result = dict(count=len(roots), initial=len(base), pairs=len(games), policies={})
    assert all(r[0][0] == 2 for r in games)
    for j, name in enumerate(names):
        w = wins(j)
        diff = np.array([int(k in w) - int(k in base) for k in range(len(roots))])
        scores = np.array([25 * r[0][j] for r in games])
        interval = ci(scores)
        ok = len(w) > len(base) and interval[1] > 50.0
        result["policies"][name] = dict(
            added=len(w - base),
            lost=len(base - w),
            net=ci(100 * diff),
            score=interval,
            vs_xiv=ci(scores - np.array([25 * r[0][1] for r in games])),
            counts=np.sum([r[1][j] for r in games], axis=0).tolist(),
            controlled=ok and len(base - w) * 200 <= len(base),
            strict=ok and not base - w,
        )
    last = ever = base
    result["steps"] = []
    for j in [6, 7, 8]:
        w = wins(j)
        result["steps"].append(
            dict(
                new=sorted(w - ever),
                recovered=sorted((w - last) & ever),
                lost=sorted(last - w),
            )
        )
        ever = ever | w
        last = w
    return result


def main():
    check()
    records = {}
    for job, keys in jobs():
        t = cpu()
        records[job] = run(job, keys)
        receipt("live-" + job, t)
    tables = {k: summary(**v) for k, v in records.items()}
    for tag in ["add", "restore"]:
        both = {
            kind: [r for k, v in records.items() if k.endswith(tag) for r in v[kind]]
            for kind in ["roots", "games"]
        }
        tables[tag] = summary(**both)
        print(tag, tables[tag]["policies"]["calibrated"])
    put(out / "policies.gz", tables)


if __name__ == "__main__":
    main()
