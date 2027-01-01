import csv
import json
from base import store, out, table
from fit import train, data

rows = []
for k in range(3):
    row, rules, _ = train(data(k), "plain_routed")
    plain = next(
        float(r["validation"])
        for r in csv.DictReader((out / "fits.csv").read_text().splitlines())
        if r["k"] == str(k) and r["model"] == "plain"
    )
    f = json.loads((out / f"fit-{k}.json").read_text())
    better = row[3] < plain
    assert not row[-1]
    models = [rules if better else f["models"]["plain"], f["models"][f["selected"]]]
    store(
        f"control-{k}.txt",
        "".join(
            " ".join(map(str, [arm, *r])) + "\n"
            for arm, terms in enumerate(models)
            for r in terms
        ),
    )
    rows.append([k, *row, int(better)])
    print(rows[-1], flush=True)
table("control.csv", "k model steps train validation terms mark_terms picked", rows)
