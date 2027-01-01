"""Independent opponent tapes conditional on the same fixed choice and later policy."""

from lab import g, out, gains, coarse, load, offers
import numpy as np
from collections import defaultdict, Counter


def compare(panel):
    rows = []
    strata = defaultdict(list)
    for j, seat, z in offers(panel):
        delta = gains(z)
        a, b = np.mean(delta[1:5]), np.mean(delta[5:])
        rows.append((j, a, b, delta[0]))
        strata[tuple(coarse(z))].append([j, seat, a, b, z[0]])
    pair_counts = Counter()
    cases = []
    for x, values in sorted(strata.items()):
        for ix, (j, s, a, b, p) in enumerate(values):
            for k, t, c, d, q in values[ix + 1 :]:
                if j == k or a * c >= 0:
                    continue
                pair_counts["first_opposite"] += 1
                if a * b > 0 and c * d > 0:
                    pair_counts["replicated"] += 1
                    if not cases:
                        cases.append(
                            dict(attrs=x, positions=[[j, s, a, b, p], [k, t, c, d, q]])
                        )
                if b * d < 0:
                    pair_counts["second_opposite"] += 1
    a = np.array(rows)
    pos = a[:, 1] > 0
    neg = a[:, 1] < 0
    n = len(rows)

    def corr(m):
        return float(np.corrcoef(m[:, 1], m[:, 2])[0, 1])

    # Resample openings, carrying both colours and all paired tapes.
    which = [[] for _ in panel]
    for i, row in enumerate(rows):
        which[row[0]].append(i)
    rng = np.random.default_rng(777014)
    samples = [
        corr(
            a[[i for j in rng.integers(len(panel), size=len(panel)) for i in which[j]]]
        )
        for _ in range(1200)
    ]
    return dict(
        n=n,
        r=corr(a),
        ci=np.percentile(samples, [2.5, 97.5]).tolist(),
        same=int((a[:, 1] * a[:, 2] > 0).sum()),
        opposite=int((a[:, 1] * a[:, 2] < 0).sum()),
        one_tied=int((a[:, 1] * a[:, 2] == 0).sum()),
        mean_if_positive=float(a[pos, 2].mean()),
        mean_if_negative=float(a[neg, 2].mean()),
        det_corr=float(np.corrcoef(a[:, 3], a[:, 1:3].mean(1))[0, 1]),
        conflict=pair_counts,
        example=cases,
    )


if __name__ == "__main__":
    r = compare(sum((load("discovery", h) for h in range(8)), []))
    print(r)
    g.write(out / "stability.json", r)
