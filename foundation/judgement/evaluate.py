"""Fixed-quota batch rankings. Outcome attributes are available only to the scorer."""

from judge_data import g, out, np, source, rows, scores, decide
from foundation.judgement.fit import seal

rates = (10, 25, 50)
batch_size = 16 * 2 * 12
fields = "eligible k beneficial harmful better worse neutral prior_lost prior_new prior_wrong credit later uses wrong_selected later_better later_worse".split()


def quota(n, r):
    return (n * r + 50) // 100


def allocation(score, k):
    if not k:
        return np.zeros_like(score, dtype=float)
    v = np.partition(score, len(score) - k)[-k]
    tied = score == v
    chosen = score > v
    return chosen + tied * ((k - chosen.sum()) / tied.sum())


def case_values(seq, suffix, full):
    j = 1 + decide(seq[1:], suffix) if full else 1
    a = seq[0][1]
    b = seq[j][1]
    c = seq[1][1]
    return (
        1,
        1,
        b > a,
        b < a,
        b > a,
        b < a,
        b == a,
        a == 1 and b != 1,
        a != 1 and b == 1,
        a != 1,
        (b - a) / 2,
        (b - c) / 2,
        j,
        a != 1,
        b > c,
        b < c,
    )


def batch(panel, h):
    examples = list(rows(panel))
    predictions = scores(
        g.load(out / f"fit{h}.gz"), np.asarray([e[4] for e in examples])
    )
    suffix = source(h)[0]
    result = {}
    for full in (True, False):
        all_values = np.array(
            [case_values(e[-1], suffix, full) for e in examples], dtype=float
        )
        ranking = {
            **predictions,
            "random": np.zeros(len(examples)),
            "oracle": all_values[:, 10],
        }
        matrix = np.asarray(list(ranking.values()))
        index = np.array([e[2] for e in examples])
        for r in rates:
            sums = np.zeros((len(ranking), len(fields)))
            for i in range(12):
                mask = index == i
                if not mask.any():
                    continue
                v = all_values[mask]
                n = len(v)
                k = quota(n, r)
                if k:
                    scores_i = matrix[:, mask]
                    cut = np.partition(scores_i, n - k, axis=1)[:, n - k, None]
                    ties = scores_i == cut
                    higher = scores_i > cut
                    weight = higher + ties * (
                        (k - higher.sum(1, keepdims=True)) / ties.sum(1, keepdims=True)
                    )
                    assert np.allclose(weight.sum(axis=1), k)
                    total = weight @ v
                else:
                    total = np.zeros_like(sums)
                for j in (0, 2, 3, 9):
                    total[:, j] = v[:, j].sum()
                sums += total
            assert np.allclose(sums[:, 4:7].sum(axis=1), sums[:, 1])
            assert sums[-1, 10] >= max(sums[:, 10]) - 1e-7
            result[f"{'full' if full else 'once'}-{r}"] = {
                m: list(map(float, z)) for m, z in zip(ranking, sums)
            }
    return result


def interval(x):
    t = {32: 2.039513, 6: 2.570582}[len(x)]
    err = t * x.std(ddof=1) / np.sqrt(len(x))
    return [float(x.mean() + s * err) for s in (0, -1, 1)]


def describe(x):
    return dict(
        batch=interval(x.mean(0)),
        history=interval(x.mean(1)),
        panels=x.reshape(6, 2, 16).mean(axis=(0, 2)).tolist(),
        fits=x.mean(1).tolist(),
    )


def summary(data):
    report = {}
    for key, methods in data["grid"][0][0].items():
        records = {}
        delta = {}
        for method in methods:
            a = np.asarray([[batch[key][method] for batch in h] for h in data["grid"]])
            delta[method] = 100 * a[:, :, 10] / batch_size
            sums = dict(zip(fields, a.sum((0, 1)) / 6))
            records[method] = dict(
                **sums,
                score=describe(50 + delta[method]),
                retention=100 * (1 - sums["prior_lost"] / data["wins"]),
            )
        for method, row in records.items():
            row["over_random"] = describe(delta[method] - delta["random"])
            row["over_confidence"] = describe(delta[method] - delta["confidence"])
            if method.endswith("/rank"):
                row["over_reuse"] = describe(delta[method] - delta["reuse/rank"])
        report[key] = records
    return report


def run():
    assert seal() == g.load(out / "seal.json")
    test = g.load(out / "exam0.gz") + g.load(out / "exam1.gz")
    data = dict(
        roots=g.digest(test),
        models=seal(),
        fields=fields,
        wins=sum(s[0][1] == 1 for _, pairs in test for pair in pairs for s in pair),
        grid=[],
    )
    for h in range(6):
        data["grid"].append(
            [batch(test[k : k + 16], h) for k in range(0, len(test), 16)]
        )
    return data


if __name__ == "__main__":
    data = run()
    g.write(out / "receipts.gz", data)
    report = summary(data)
    g.write(out / "report.json", report)
    print(report["full-25"]["cross/rank"]["over_random"])
