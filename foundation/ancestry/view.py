"""Build an offline view of real controller receipts and aggregate outcomes."""

from origins import fetch, out, g
from pathlib import Path
import json


def build():
    d = Path(__file__).parent
    totals = g.load(out / "summary.json")
    private = g.load(out / "qualified.json")
    reach = g.load(out / "depth.json")
    sample = {}
    for h in range(6):
        model = fetch(f"model{h}")
        blocks = {root: chr(65 + b) for b in range(8) for root, _ in fetch(f"h{h}b{b}")}
        info = {}
        for key, r in model["nodes"].items():
            links = r["origin"]
            info[key[:12]] = dict(
                pin=r["model"]["pin"][:12] if r["model"] else None,
                count=r["rows"],
                blocks=sorted({blocks[x] for x in r["direct"]}),
                ancestors=sorted({blocks[x] for x in r["closure"]}),
                immediate=sum(len(p["direct_overlap"]) for p in links),
                indirect=sum(len(p["indirect_only"]) for p in links),
                grants=sum(r["decision"]),
                producer=[p["labels"][0][:12] for p in links if p["labels"]],
                execute=[p[:12] for p in r["execute"][:1]],
            )
        assert len(info) == len(model["nodes"])
        sample[h] = dict(
            records=info,
            paths={
                n: {k: [j[:12] for j in v] for k, v in o.items()}
                for n, o in model["paths"].items()
            },
            private=private["histories"][h]["records"],
        )
    data = dict(totals=totals, sample=sample, reach=reach)
    (d / "Ancestry.html").write_text(
        (d / "view.template")
        .read_text()
        .replace("DATAHERE", json.dumps(data, separators=(",", ":")))
    )


if __name__ == "__main__":
    build()
