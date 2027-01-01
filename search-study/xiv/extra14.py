"""Preregistered fresh test and pooled descriptive comparisons on fixed fixtures."""

from common14 import (
    Sampler,
    read,
    put,
    out,
    policy,
    signature,
    canonical,
    training,
    held,
    receipt,
    cpu,
)
from qualify14 import tasks, evaluate, initial
from results14 import report, ci, names
from statistics import mean
import random
import numpy as np


def new_terms():
    screen = read(out / "screen.json")
    banned = {signature(r) for s in training + held for r in policy(s, "restore")}
    banned.update(signature(v["term"]) for v in screen["fixtures"].values())
    selected = {}
    for s in (102, 103):
        freq = screen["counts"][f"{s}-add"]
        terms = policy(s, "add")
        n = 0
        for j in sorted(range(len(freq)), key=lambda i: -freq[i]):
            sig = signature(terms[j])
            if sig in banned or freq[j] < 32:
                continue
            banned.add(sig)
            selected[f"{s}-add-{j}"] = dict(term=terms[j], changes=freq[j])
            n += 1
            if n == 3:
                break
        assert n == 3
    return selected


def extend(seen, data):
    for v in data.values():
        for r in v["rows"]:
            k = canonical("c", *r[:2])
            assert k not in seen
            seen.add(k)


def sample():
    selected = new_terms()
    put(out / "extra.json", selected)
    seen = initial()
    for key, i, _ in tasks():
        extend(seen, read(out / f"{key}-{i}.gz"))
    for j, key in enumerate(sorted(selected)):
        path = out / f"extra-{key}.gz"
        if path.exists():
            extend(seen, read(path))
            continue
        t = cpu()
        sampler = Sampler(seen)
        data = {}
        for k, (tag, n) in enumerate(
            [("challenge", 512), ("roots", 4096), ("games", 2048)]
        ):
            rows, _ = sampler.sample(tag, key, n, 185000000 + j * 10 + k)
            d = dict(rows=rows)
            if tag == "games":
                d["scores"] = evaluate(key, "play", rows)
            else:
                d["proof"] = evaluate(key, "proof", rows)
                if tag == "challenge":
                    d["trace"] = evaluate(key, "inspect", rows)
            data[tag] = d
        put(path, data)
        receipt(f"extra-{key}", t)


def paired(ch, seed):
    z = np.array([(r[2][1] - r[1][1]) / 2 for r in ch["proof"]])
    n = len(z)
    order = list(range(n))
    random.Random(seed).shuffle(order)
    t = ch["trace"]
    rows = np.random.default_rng(seed).integers(0, n, (4000, n))
    result = []
    for j in (8, 7):
        p = sorted(order, key=lambda i: -t[i][2][j])
        top = np.partition(np.argsort(p)[rows], n // 2 - 1, axis=1)[:, : n // 2]
        result.append(100 * z[p][top].sum(axis=1) / n)
    return result[0] - result[1]


def combined(files):
    data = [read(out / f) for f in files]
    y = {}
    for name in (
        "off",
        "full",
        "half",
        "local",
        "ranks",
        "expanded",
        "xiii",
        "unanimous",
    ):
        j = names.index(name)
        scores = [25 * r[j] for trial in data for r in trial["games"]["scores"]]
        roots = [
            r[j + 1][2] - r[1][2] for trial in data for r in trial["roots"]["proof"]
        ]
        y[name] = dict(
            score=ci(scores),
            net=ci([100 * x for x in roots]),
            initial=sum(r[1][2] for trial in data for r in trial["roots"]["proof"]),
            added=roots.count(1),
            lost=roots.count(-1),
        )
    y["paired"] = ci(
        [25 * (r[8] - r[7]) for trial in data for r in trial["games"]["scores"]]
    )
    return y


def main():
    sample()
    t = cpu()
    details = {}
    bootstrap = []
    for j, key in enumerate(sorted(new_terms())):
        trial = read(out / f"extra-{key}.gz")
        seed = 186000000 + j
        details[key], _ = report(trial, seed)
        bootstrap.append(paired(trial["challenge"], seed))
    put(out / "extra-details.gz", details)
    diff = {
        k: v["rank"]["xiii"]["uplift"] - v["rank"]["expanded"]["uplift"]
        for k, v in details.items()
    }
    histories = [
        mean(v for k, v in diff.items() if k.startswith(str(s))) for s in (102, 103)
    ]
    contrast = dict(
        per_term=diff,
        histories=histories,
        mean=mean(histories),
        interval=np.quantile(np.mean(bootstrap, axis=0), [0.025, 0.975]).tolist(),
    )
    print(contrast)
    for family in ("add", "restore", "extra"):
        files = (
            [f"extra-{key}.gz" for key in details]
            if family == "extra"
            else [f"{k}-{i}.gz" for k, i, _ in tasks() if family in k]
        )
        contrast[family] = combined(files)
    put(out / "contrast.json", contrast)
    receipt("contrast", t)


if __name__ == "__main__":
    main()
