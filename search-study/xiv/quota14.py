"""Exploratory quota exchange after the predeclared secondary comparison."""

import random
from common14 import read, out, put
from results13 import stats


def main():
    detail = {}
    pool = []
    for j, key in enumerate(sorted(read(out / "extra.json"))):
        ch = read(out / f"extra-{key}.gz")["challenge"]
        z = [(r[2][1] - r[1][1]) / 2 for r in ch["proof"]]
        indices = list(range(len(z)))
        random.Random(186000000 + j).shuffle(indices)
        scores = {
            name: [t[2][i] for t in ch["trace"]]
            for i, name in [(7, "XIV"), (8, "XIII")]
        }
        pool.extend(zip(z, scores["XIII"], scores["XIV"], strict=True))
        quotas = {name: sum(v > 0 for v in s) for name, s in scores.items()}
        quotas["half"] = len(z) // 2
        detail[key] = {}
        for source, n in quotas.items():
            detail[key][source] = {}
            for name, s in scores.items():
                selected = set(sorted(indices, key=lambda i: -s[i])[:n])
                if name == source:
                    assert selected == {i for i, y in enumerate(s) if y > 0}
                detail[key][source][name] = stats(z, selected)
    put(out / "quotas.json", detail)
    indices = list(range(len(pool)))
    random.Random(186000010).shuffle(indices)
    combined = {}
    for q in ("XIII", "half", "XIV"):
        n = sum(v[q]["XIII"]["k"] for v in detail.values())
        combined[q] = {}
        for j, name in enumerate(["XIII", "XIV"], 1):
            keep = sorted(indices, key=lambda i: -pool[i][j])[:n]
            combined[q][name] = dict(
                stats([r[0] for r in pool], set(keep)),
                allocation=[sum(k // 512 == i for k in keep) for i in range(6)],
            )
            print(
                "pooled",
                q,
                name,
                combined[q][name]["value"],
                combined[q][name]["allocation"],
            )
    put(out / "pooled.json", combined)
    for q in ("XIII", "half", "XIV"):
        for name in ("XIII", "XIV"):
            print(
                q,
                name,
                *(
                    sum(v[q][name][a] for v in detail.values())
                    for a in ("k", "value", "retained", "prevented", "uniform")
                ),
            )


if __name__ == "__main__":
    main()
