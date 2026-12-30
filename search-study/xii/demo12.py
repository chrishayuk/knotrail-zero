"""Offline inspector, using archived scores and separately solved move values."""

from pathlib import Path
import json, gzip

d = Path(__file__).resolve().parent


def load(f):
    return json.loads(
        gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_bytes()
    )


def main():
    witness = load(d / "results/witness.json")
    roots = load(d.parent / "xi/results/address/end.json.gz")
    selected = []
    for w in witness:
        if w["index"] == 5087:
            continue
        path, a, b = roots[w["index"]]
        assert len(path) % 4 == 0
        w["board"] = "".join(
            "B" if a & (1 << i) else "W" if b & (1 << i) else "." for i in range(64)
        )
        selected.append(w)
    table = {}
    names = [
        "off",
        "full",
        "quarter",
        "half",
        "threequarters",
        "binary",
        "continuous",
        "competition",
        "consequence",
    ]
    for g, title in (("o", "Othello"), ("c", "Connect Four")):
        data = load(d / f"results/replication/{g}-summary.json")
        table[title] = [
            [k, len(data[k]["added"]), len(data[k]["lost"]), data[k]["score"][0]]
            for k in names
        ]
    s = (
        (d / "Authority.template")
        .read_text()
        .replace("@@CASES@@", json.dumps(selected))
        .replace("@@TABLE@@", json.dumps(table))
    )
    (d / "Authority.html").write_text(s)


if __name__ == "__main__":
    main()
