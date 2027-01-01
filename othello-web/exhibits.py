"""Copy only the small, named public-review exhibits. No run directories."""

from pathlib import Path
import csv
import json
import re
import shutil

root = Path("search-study")
dest = Path("othello-web/v1")


def source(study, name):
    return root / study / "results" / name


def get(study, name):
    return json.loads(source(study, name + ".json").read_text())


def rows(study, name):
    with source(study, name + ".csv").open() as f:
        return list(csv.DictReader(f))


def write(name, x):
    (dest / "data" / f"{name}.json").write_text(
        json.dumps(x, separators=(",", ":")) + "\n"
    )


for name in ["heatmap", "node305", "inference", "interaction", "decision"]:
    p = root / ("iv" if name == "heatmap" else "consume") / (name + ".html")
    shutil.copyfile(p, dest / "exhibits" / p.name)
    m = re.search(r"const (?:data|evidence|samples)=", p.read_text())
    data = json.JSONDecoder().raw_decode(p.read_text()[m.end() :])[0]
    write(name, data)
write(
    "persistence",
    {
        **{x: get("iv", x) for x in ["counterexample", "trace", "layers"]},
        **{x: rows("iv", x) for x in ["recursion", "preference", "persistence"]},
        "size": rows("consume", "size"),
    },
)
write(
    "game6077",
    dict(
        case=get("use", "swings")["better"],
        scores=rows("continuity", "6077"),
        lines=rows("continuity", "lines"),
        terms=rows("continuity", "attribution"),
    ),
)
write(
    "address", {k: get("address", k + "-demonstration") for k in ["random", "league"]}
)
write("edit", get("consume", "edit")["pins"])
# Only the five witnessed expression tests need these coefficients.
certificates = {}
for r in json.loads((dest / "data/interaction.json").read_text()):
    k = r["fit"]
    item = get("consume", ("plateau" if k < 3 else "induced") + "-" + str(k % 3))
    old = {t[0] for t in item["stalled"]}
    terms = [t + [int(t[4] > 0 and t[4] not in old)] for t in item["library"]]
    certificates[k] = [get("consume", "catalogs")[f"{k % 3}-chain-512"], terms]
(dest.parent / "evidence/witness.json").write_text(
    json.dumps(certificates, separators=(",", ":")) + "\n"
)
