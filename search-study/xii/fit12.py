"""Outcome-trained applicability. No assessment records are consulted."""

from xii import read, put, out, cpu, record, sha
import numpy as np

arms = ["binary", "continuous", "competition", "consequence"]
fixed = {"off": 0.0, "full": 1.0, "quarter": 0.25, "half": 0.5, "threequarters": 0.75}
names = list(fixed) + arms + [a + str(i) for a in arms for i in range(3)]


def fit(X, y, depth=3):
    avg = float(y.mean())
    leaf = dict(n=len(y), value=avg)
    if depth == 0 or len(y) < 64:
        return leaf
    split = None
    gain = 1.0e-9
    for f, x in enumerate(X.T):
        ix = np.argsort(x, kind="stable")
        a = x[ix]
        den = np.arange(1, len(ix))
        cum = np.cumsum(y[ix])[:-1]
        ok = (a[:-1] < a[1:]) & (den >= 32) & (len(ix) - den >= 32)
        decrease = np.where(
            ok, (cum - den * avg) ** 2 * len(ix) / (den * (len(ix) - den)), 0.0
        )
        j = int(decrease.argmax())
        if decrease[j] > gain + 1e-10:
            gain = decrease[j]
            split = (f, float(a[j]))
    if split is not None:
        f, t = split
        m = X[:, f] <= t
        leaf.update(
            col=f,
            threshold=t,
            left=fit(X[m], y[m], depth - 1),
            right=fit(X[~m], y[~m], depth - 1),
        )
    return leaf


def tree_text(r, continuous):
    if "col" not in r:
        w = (1 + r["value"]) / 2 if continuous else float(r["value"] > 0)
        return f"-1 {w}"
    return " ".join(
        [
            str(r["col"]),
            str(r["threshold"]),
            tree_text(r["left"], continuous),
            tree_text(r["right"], continuous),
        ]
    )


def models(trees, count):
    rules = [f"mean 1 -1 {x}" for x in fixed.values()]
    detail = []
    for arm in arms:
        raw = [tree_text(x[arm], arm == "continuous") for x in trees]
        vote = "mean" if arm == "continuous" else "vote"
        rules.append(vote + " 3 " + " ".join(raw))
        detail.extend("mean 1 " + s for s in raw)
    assert len(names) == len(rules + detail)
    return "\n".join((rules + detail)[:count]) + "\n"


def main():
    lock = {}
    for g in ("o", "c"):
        trees = []
        for i in range(3):
            f = out / f"{g}-train{i}.gz"
            lock[f.name] = sha(f.read_bytes())
            r = read(f)["rows"]
            X = np.array([z[-2] for z in r])
            outcomes = np.array([z[-1] for z in r]).reshape(-1, 6, 2)
            differences = (outcomes[:, :, 1] - outcomes[:, :, 0]) / 2.0
            y = differences[:, :2].mean(axis=1)
            alt = differences[:, 2:].mean(axis=1)
            t = cpu()
            base = fit(X[:, :8], y)
            trees.append(
                dict(
                    binary=base,
                    continuous=base,
                    competition=fit(X, y),
                    consequence=fit(X, alt),
                )
            )
            record(g + str(i) + "-fit", cpu() - t)
            print(
                g,
                i,
                round(y.mean(), 5),
                round(alt.mean(), 5),
                [tr.get("col") for tr in trees[-1].values()],
            )
        f = out / f"{g}-trees.json"
        put(f, trees)
        lock[f.name] = sha(f.read_bytes())
        for count in (9, len(names)):
            f = out / f"{g}-models{count}.txt"
            text = models(trees, count)
            if f.exists():
                assert f.read_text() == text
            else:
                f.write_text(text)
            lock[f.name] = sha(f.read_bytes())
    put(out / "lock.json", dict(names=names, sha=lock))


if __name__ == "__main__":
    main()
