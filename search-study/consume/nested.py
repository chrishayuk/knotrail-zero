"""Second-use causal test on independent exact endgames."""

from shared_v import res, work, digest, table, store
from simplify import analyze
from replicate_eval import endgames, exact, setup, export, interval
import numpy as np
import copy
import json
import gzip
import subprocess
import sys

labels = ["full", "remove", "restrict"]


def programs(k):
    for f, h in json.loads((res / "induced-lock.json").read_text()).items():
        assert digest(res / f) == h
    setup(k)
    models = {}
    rows = []
    for h, name in enumerate(["plateau", "induced"]):
        stream = k + 3 * h
        info = json.loads((res / f"{name}-{k}.json").read_text())
        terms = info["library"]
        old = {t[0] for t in info["stalled"]}
        chain = {r[0]: r for r in terms}
        ids = {r[0] for r in terms if r[4] and r[4] not in old}
        ancestors = set(ids)
        for node in ids:
            while chain[node][4]:
                node = chain[node][4]
                ancestors.add(node)
        audit = analyze(stream, [t for t in terms if t[0] in ancestors])
        hits = [r for r in audit if r[1] in ids]
        rows.extend(hits)
        restricted = {r[1] for r in hits if r[7] >= 2 and not r[8]}
        for label, block in zip(labels, [set(), ids, restricted], strict=True):
            model = copy.deepcopy(terms)
            for t in model:
                if t[0] in block:
                    t[-1] = 0
            models[f"{h}-{label}"] = model
        print(stream, len(ids), len(restricted), flush=True)
    export(k, models, "nested", [(67, key) for key in models])
    return rows


def run(k, data):
    name = f"nested-{k}.gz"
    if not (res / name).exists():
        assert "run" in sys.argv
        payload = "".join(f"{a} {b}\n" for (a, b), _ in data)
        out = subprocess.check_output(
            [work / "player/verify", str(k), "nested"], input=payload.encode()
        )
        store(name, gzip.compress(out, mtime=0))
    rows = []
    for s, (_, truth) in zip(gzip.open(res / name, "rt"), data, strict=True):
        known, y = s.split("|")
        assert exact(known) == truth
        rows.append(list(map(int, y.split())))
    print("trees", k, flush=True)
    return np.array(rows).reshape(len(rows), 2, len(labels), 2)


def main():
    if "trees" not in sys.argv:
        stats = []
        for k in range(3):
            stats += programs(k)
        table(
            "nested-terms.csv",
            "stream term dependency depth possible constant needed distinct_gates proportional_to numerator denominator weight",
            stats,
        )
    if "export" in sys.argv:
        return
    data = endgames(16384, 977031, "nested-proofs.gz")
    assert len(data) == 32768
    v = np.stack([run(k, data) for k in range(3)])
    rows = []
    for name, sl in [
        ("all", slice(None)),
        ("random", slice(16384)),
        ("shift", slice(16384, None)),
    ]:
        for group, part in [
            ("all", slice(None)),
            ("first", slice(1)),
            ("second", slice(1, 2)),
        ]:
            for i, ref in enumerate(labels[1:], 1):
                a = v[:, sl, part]
                changes = a[:, :, :, 0, 0] != a[:, :, :, i, 0]
                d = (a[:, :, :, 0, 1] == 1) * 1 - (a[:, :, :, i, 1] == 1)
                rows.append(
                    [
                        name,
                        group,
                        ref,
                        d.shape[1],
                        changes.sum(),
                        (d > 0).sum(),
                        (d < 0).sum(),
                        (d[d != 0]).sum(),
                        *interval(d.mean((0, 2))),
                        " ".join(map(str, d.sum(1).ravel())),
                    ]
                )
    table(
        "nested.csv",
        "panel fits intervention n first_changes gained lost net delta low high differences_by_fit",
        rows,
    )


if __name__ == "__main__":
    main()
