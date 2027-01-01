"""When do policies reverse order under the active downstream programme?"""

from score import read
from collections import Counter


def changes():
    for j in range(2):
        d = read(f"exam{j}.gz")
        for h in range(6):
            q = d["plans"][f"{h}-future"]
            reference = d["plans"][f"{h}-fixed"]
            for i, p in enumerate(d["paths"]):
                a, b = [d["proofs"][k][i][0] for k in d["standalone"]]
                x, y = [d["proofs"][k][i][0] for k in q["pair"]]
                if a != b and (a, b) == (y, x):
                    offers = d["observations"][bytes(p).hex()][0]
                    yield (
                        j,
                        h,
                        i,
                        offers[0] == offers[1],
                        reference["initial"][i] == y,
                        q["initial"][i] == y,
                    )


if __name__ == "__main__":
    rows = list(changes())
    print(
        "reversals",
        len(rows),
        "distinct positions",
        len({(j, i) for j, h, i, *_ in rows}),
    )
    print("agreement", sum(r[3] for r in rows))
    print("fixed correct / future correct", Counter((r[4], r[5]) for r in rows))
