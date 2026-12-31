"""Post hoc ceilings on identical ranking budgets. Never used to fit a model."""

from judge_data import g, out, rows, np
from foundation.judgement.verify import independent
from foundation.judgement.replicate import exams, histories
from foundation.judgement.evaluate import quota


def best(x, k):
    return np.sort(x)[..., len(x[0]) - k :].sum(axis=1).mean()


def tied(x, labels, k):
    means = x.mean(axis=0)
    offered = np.zeros(len(labels))
    for key in set(labels):
        group = [j for j, f in enumerate(labels) if f == key]
        offered[group] = means[group].mean()
    return best(offered[None, :], k)


def audit(rep):
    panel = exams(rep)
    hs = histories if rep else range(6)
    totals = dict(private=0, shared=0, coarse=0, full=0, once=0, random=0)
    cases = []
    different = opposite = ever = 0
    for start in range(0, 512, 16):
        block = list(rows(panel[start : start + 16]))
        for i in range(12):
            records = [(r, seat, x, s) for r, _, j, seat, x, s in block if i == j]
            if not records:
                continue
            k = quota(len(records), 25)
            all_gains = []
            for r, seat, x, s in records:
                uses = [independent(s, h) for h in hs]
                y = [(s[t][1] - s[0][1]) / 2 for t in uses]
                all_gains.append(y)
                different += min(y) != max(y)
                ever += max(y) > 0
                if min(y) < 0 < max(y):
                    opposite += 1
                    if not cases:
                        cases.append(
                            dict(
                                opening=start + r,
                                source=i,
                                seat=seat,
                                features=x,
                                actions=s[0][-2:],
                                base=s[0][1],
                                values=y,
                                uses=uses,
                                histories=list(hs),
                            )
                        )
            mat = np.array(all_gains).T
            totals["private"] += best(mat, k)
            totals["shared"] += best(mat.mean(axis=0, keepdims=True), k)
            totals["random"] += k * mat.mean()
            totals["coarse"] += tied(mat, [tuple(row[2][:4]) for row in records], k)
            totals["full"] += tied(mat, [tuple(row[2]) for row in records], k)
            # Pick by one-use credit with uniform boundary ties, then allow the original suffix.
            once = np.array([(s[1][1] - s[0][1]) / 2 for _, _, _, s in records])
            if k:
                cut = np.sort(once)[-k]
                w = (once > cut) + (once == cut) * (
                    (k - sum(once > cut)) / sum(once == cut)
                )
                totals["once"] += (mat @ w).mean()
    z = {m: 50 + float(v) * 100 / (512 * 24) for m, v in totals.items()}
    original = g.load(out / ("replica.json" if rep else "report.json"))["full-25"]
    for m, r in [("private", "oracle"), ("random", "random")]:
        assert abs(z[m] - original[r]["score"]["batch"][0]) < 1e-8
    return dict(
        score=z, opposite=opposite, changed=different, ever_helpful=ever, example=cases
    )


if __name__ == "__main__":
    report = {name: audit(rep) for name, rep in [("initial", False), ("replica", True)]}
    g.write(out / "hindsight.json", report)
    print(report)
