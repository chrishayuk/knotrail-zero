"""Partition squared error into the mean residual per position and remaining within-position error."""

from results import *

data = get("pred.gz")
out = {}
for j, teacher in enumerate(["rc", "A"]):
    losses = []
    for h, group in enumerate(data):
        rows = []
        for pos in group:
            y = pos["y"][j]
            contrasts = []
            for model in ("destination", "generic"):
                v = pos["est"][model]
                err = [(a - b) / 2 for a, b in zip(v, y, strict=True)]
                total = mean(e * e for e in err)
                common = mean(err) ** 2
                contrasts.append(
                    [total, common, total - common, 50 + 50 * y[v.index(max(v))]]
                )
            rows.append([a - b for a, b in zip(*contrasts)])
        losses.append(list(map(mean, zip(*rows))))
    out[teacher] = dict(
        zip(["loss", "level", "within", "selection"], map(ci, zip(*losses)))
    )
    out[teacher]["history"] = losses
    print(
        teacher,
        out[teacher]["loss"],
        out[teacher]["level"],
        out[teacher]["within"],
        out[teacher]["selection"],
    )
put("partition.json", out)
