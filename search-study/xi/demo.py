"""Static, fully local reconstruction. Retain ties within each scatter point."""

from lattice import read, out, decode, modes
from xi_frontier import measures
import json
from pathlib import Path


def build():
    data = []
    frontier = read(out / "frontier.gz")
    for h in range(12):
        extra = read(out / f"stress/all-{h}.gz")
        for r, f, w in zip(
            read(out / f"lattice-{h}.gz"),
            read(out / f"fresh-{h}.gz"),
            extra,
            strict=True,
        ):
            row = dict(
                h=h,
                j=r["j"],
                accepted=r["accepted"],
                slots=[v[1:3] for v in r["block"]],
            )
            n, g, l, p = measures(r["wins"], r["pairs"])
            base = decode(w["wins"][0])
            lookup = {}
            for name, points in zip(f["names"], f["pairs"]):
                k, s = name.split("-")
                m = frontier[len(data)][k]["menu"][s]
                lookup[m + 256 * modes.index(k)] = sum(map(int, points))
            row["n"] = [n, base.bit_count()]
            row["values"] = []
            for i, a in enumerate(w["wins"]):
                v = decode(a)
                row["values"].append(
                    [
                        g[i],
                        l[i],
                        p[i],
                        (v & ~base).bit_count(),
                        (base & ~v).bit_count(),
                        lookup.get(i),
                    ]
                )
            row["choices"] = [frontier[len(data)][k]["menu"] for k in modes]
            data.append(row)
    initial = next(
        i
        for i, r in enumerate(data)
        if not r["accepted"]
        and r["values"][255][1]
        and r["values"][r["choices"][0]["maximum"]][0] >= 2
        and r["values"][r["choices"][0]["maximum"]][4]
    )
    file = Path(__file__).with_name("Interference.html")
    file.write_text(
        file.with_suffix(".template")
        .read_text()
        .replace("@@DATA@@", json.dumps(data, separators=(",", ":")))
        .replace("@@START@@", str(initial))
        .replace("@@WIT@@", json.dumps(read(out / "address/witness.json")))
        .replace("@@DOSE@@", json.dumps(read(out / "address/summary.json")))
    )
    print("initial", initial, "bytes", file.stat().st_size)


if __name__ == "__main__":
    build()
