"""Join costs, fit, transfer and ability turnover without any reselection."""

import csv
import numpy as np
from represent2_exam import config, agent
from represent2_depth import root, lab
from represent2_scores import table


def read(key):
    with (root / (key + ".csv")).open() as f:
        yield from csv.DictReader(f)


def fit_score(cfg, name, source):
    scorer = agent(cfg, name)
    states, masks = [], []
    for row in source.read_text().splitlines():
        _, s, label = row.split()
        states.append(s)
        masks.append(label)
    choices = scorer.choices(states, range(len(states)))
    scorer.close()
    assert len(choices) == len(states)
    got = [v[a] for v, a in zip(masks, choices)]
    assert set(got) <= {"0", "1"}
    return [len(choices), got.count("1"), round(100 * got.count("1") / len(choices), 4)]


def run():
    cfg = config()
    r = {
        (a["sample"], a["model"]): a["pct"]
        for a in read("accuracy")
        if a["stratum"] == "all"
    }
    g = {a["model"]: a["guaranteed"] for a in read("strategies")}
    c = {a["model"]: a for a in read("cost")}
    m = {(a["opponent"], a["model"]): a["pct"] for a in read("games")}
    rows = []
    for name in cfg["panels"]:
        if name.startswith(("frozen-", "exact-", "visits-")):
            continue
        src = lab / "examples.txt"
        training = "optimal"
        if name.startswith(("step-", "history-")):
            src = lab / ("true-" + name.split("-")[-1] + ".txt")
        if name.startswith(("self-", "own-")):
            training = "visit"
            src = lab / "autonomous" / (name.split("-")[-1] + ".txt")
        if name == "permuted":
            training = "permuted"
            src = lab / "random-1024.txt"
        row = [
            name,
            training,
            *fit_score(cfg, name, src),
            *[r[z, name] for z in ("held", "fresh", "public", "conflict")],
            g[name],
            *[m.get((z, name), "") for z in ("arena", "mcts")],
            c[name]["bytes"],
            c[name]["median_cpu_us"],
        ]
        rows.append(row)
        print(*row, flush=True)
    table(
        "learning",
        "model supervision oriented optimal fit_pct development fresh public conflict guarantees arena mcts bytes cpu_us",
        rows,
    )
    timings = []
    for p in sorted(lab.rglob("*.time")):
        rec = p.read_text().strip().split(",")
        if len(rec) == 5 and (lab / (rec[0] + ".cmd")).exists():
            timings.append(
                [*rec, (lab / (rec[0] + ".cmd")).read_text().splitlines()[0]]
            )
    table(
        "training",
        "fit wall_s user_s sys_s cumulative_child_peak_bytes command",
        timings,
    )
    small = []
    for t in ["dev", "fresh"]:
        x = {(r["model"], r["block"]): float(r["pct"]) for r in read("blocks-" + t)}
        for a, b in [("spread", "raw"), ("spread", "net"), ("net", "raw")]:
            left, right = [
                np.array([x[k, str(i)] for i in range(1, 9)]) for k in [a, b]
            ]
            d = left - right
            small.append(
                [
                    t,
                    a,
                    b,
                    left.mean(),
                    right.mean(),
                    d.mean(),
                    d.min(),
                    d.max(),
                    sum(d > 0),
                    d.std(ddof=1),
                ]
            )
    table(
        "block-summary",
        "sample candidate reference mean_pct reference_pct delta min_delta max_delta blocks_ahead sd_delta",
        small,
    )


if __name__ == "__main__":
    run()
