"""Build the static CAPABILITY viewer from aggregate ledgers, without positions."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "results"
study = root / "achievable"


def records(file):
    lines = file.read_text().splitlines()
    fields = lines[0].split()
    return [dict(zip(fields, row.split())) for row in lines[1:]]


def select(data, **filters):
    row, = [item for item in data if all(item[k] == v for k, v in filters.items())]
    return row


def counts(row, keys):
    return [int(row[name]) for name in keys.split()]


def build():
    for panel in range(8):
        estimates = records(study / f"estimates-{panel}.txt")
        plays = records(study / f"panel-{panel}.txt")
        trials = records(study / f"interventions-{panel}.txt")
        for seed in "101 102 103 1 2 3".split():
            proposals = [select(estimates, history=seed, cohort="root", target=key,
                                estimate="execution") for key in ["game", "bank", "execution"]]
            sizes = {sum(counts(r, "yes no")) for r in proposals}
            size, = sizes
            funnel = [size, *(int(r["yes"]) for r in proposals)]
            assert sorted(funnel, reverse=True) == funnel
            corrections = [counts(select(plays, history=seed, method=id),
                                  "won retained kept_entry acquired lost")
                           for id in ["entry", "game", "portfolio", "execution", "simple", "unprotected"]]
            base = select(plays, history=seed, method="entry")
            rates = [counts(select(trials, history=seed, cohort=group, prediction="any"),
                            "cases local complete") for group in ["exit", "later"]]
            assert rates[0][0] + int(base["entry"]) == int(base["available"])
            yield dict(panel=panel, seed=seed, proposals=funnel, corrections=corrections,
                       plan=counts(base, "original available entry"),
                       accuracy=counts(proposals[2], "better tied worse"), rates=rates)


template = Path(__file__).with_suffix(".html").read_text()
assert template.count("/* DATA */") == 1
payload = json.dumps(list(build()), separators=(",", ":"))
(study / "explorer.html").write_text(template.replace("/* DATA */", payload))
