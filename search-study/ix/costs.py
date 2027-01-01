"""Component costs and cross-history predictive diagnostics."""

import numpy as np
from curriculum import read, put, out, methods, controls
from choose import xy


def costs():
    train = read(out / "cpu.gz")
    exam = read(out / "exam-cpu.json")
    pub = {}
    for m in methods:
        data = [v for run in train["arms"][m] for v in run]
        times = [v for d in data for v in d["native"]]
        assert len(data) == 120
        pub[m] = dict(
            cpu=sum(d["total"] for d in data),
            gather=sum(d["collection"] for d in data),
            rss=max(v[2] for v in times),
            stored=sum((out / f"{m}-{h}.gz").stat().st_size for h in range(12)),
            scores=sum(
                2 * r["fit"]["actions"]
                for h in range(12)
                for r in read(out / f"{m}-{h}.gz")
            ),
        )
    diag = []
    for i, params in enumerate(read(out / "rules.json")):
        hs = [h for h in range(12) if h not in params["train"]]
        x, y = map(
            np.asarray,
            zip(
                *(
                    xy(r)
                    for h in hs
                    for m in controls
                    for r in read(out / f"{m}-{h}.gz")
                )
            ),
        )
        y0 = np.array(
            [
                xy(r)[1]
                for h in params["train"]
                for m in controls
                for r in read(out / f"{m}-{h}.gz")
            ]
        ).mean()
        yhat = x @ params["coef"] + params["offset"]
        diag.append(
            dict(
                test=hs,
                r=float(np.corrcoef(y, yhat)[0, 1]),
                relative_mse=float(((y - yhat) ** 2).sum() / ((y - y0) ** 2).sum()),
            )
        )
    return dict(
        training=pub,
        selector=train["fit"],
        diagnostics=diag,
        exam=sum(a[0] for r in exam for a in r.values()),
    )


if __name__ == "__main__":
    put(out / "costs.json", costs())
