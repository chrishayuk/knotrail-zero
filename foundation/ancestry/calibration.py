"""Secondary descriptive comparisons across six independent teaching histories."""

from origins import out, g, fetch, arms, depths
from statistics import mean, stdev
from math import sqrt
from prospect import chain, gain


def history(v):
    c = mean(v)
    e = 2.570582 * stdev(v) / sqrt(6)
    return dict(average=c, bounds=[c - e, c + e], values=v)


def run():
    z = fetch("effects")
    outdata = {}
    for d in depths:
        data = z[str(d)]
        block = {}
        for m in arms:
            raw = [h[m]["optimism"] for h in data]
            err = [h[m]["whole_optimism"] for h in data]
            block[m] = dict(
                bias=history(raw),
                whole_bias=history(err),
                mae=mean(map(abs, raw)),
                whole_mae=mean(map(abs, err)),
                growth=history([v - x[m]["optimism"] for v, x in zip(raw, z["1"])]),
                vs_reuse=history(
                    [h["reused"]["optimism"] - v for h, v in zip(data, raw)]
                ),
            )
        # Same frozen suffix for reused vs prospective by construction.
        assert all(h["reused"]["pin"] == h["prospective"]["pin"] for h in data)
        # Measure possible deployment mismatch of the out-of-fold label producers
        # by separately forcing the final assembled suffix on its own evidence.
        block["refit"] = history(
            [
                gain(fetch(f"h{h}b0"), chain(fetch(f"model{h}"), d, "cross"))[0]
                - r["cross"]["estimate"]
                for h, r in enumerate(data)
            ]
        )
        outdata[str(d)] = block
    return outdata


if __name__ == "__main__":
    r = run()
    g.write(out / "calibration.json", r)
    for m in arms:
        t = r["8"][m]
        print(
            m,
            "MAE",
            round(t["mae"], 3),
            round(t["whole_mae"], 3),
            "vs reuse",
            t["vs_reuse"]["bounds"],
        )
    print("growth", r["8"]["reused"]["growth"], "refit", r["8"]["refit"])
