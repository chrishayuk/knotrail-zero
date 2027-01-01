"""Exploratory diagnostic. Compare autonomous mean signs to independent exact signs."""

from evidence15 import out, read, put, families
from fit15 import sizes


def main():
    tables = {}
    offsets = read(out / "offsets.json")
    for kind in families:
        for i in range(2):
            for key in read(out / "offers.json")[kind]:
                name = f"{i}-{key}"
                proof = read(out / f"exam-{name}.gz")["proof"]
                value = sum((r[2][1] - r[1][1]) / 2 for r in proof) / len(proof)
                tables[name] = dict(
                    family=kind,
                    exact=value,
                    gains=[offsets[name][str(k)]["gain"] for k in sizes],
                )
        rows = [r for r in tables.values() if r["family"] == kind and r["exact"] != 0]
        print(kind, len(rows), "positive", sum(r["exact"] > 0 for r in rows))
        for j, k in enumerate(sizes):
            print(
                k,
                "correct",
                sum(r["exact"] * r["gains"][j] > 0 for r in rows),
                "unresolved",
                sum(r["gains"][j] == 0 for r in rows),
            )
    put(out / "signs.json", tables)


if __name__ == "__main__":
    main()
