from results import *

out = {}
for clip in (True, False):
    history = []
    for h in range(6):
        delta = []
        for p, lines, est in get(f"o-confirm{h}.gz"):
            y = [(t > 0) - (t < 0) for _, t in lines]
            effects = []
            for a in ("destination", "generic"):
                pred, k = est[a]
                if clip:
                    pred = [max(-1, min(1, v)) for v in pred]
                e = [(x - z) / 2 for x, z in zip(pred, y, strict=True)]
                total = mean(x * x for x in e)
                level = mean(e) ** 2
                effects.append((total, level, total - level, 50 + 50 * y[k]))
            delta.append([x - y for x, y in zip(*effects)])
        history.append(list(map(mean, zip(*delta))))
    out[str(clip)] = d = dict(
        zip(["total", "level", "within", "score"], map(ci, zip(*history)))
    )
    print(clip, d)
    d["histories"] = history
put("replicated.json", out)
