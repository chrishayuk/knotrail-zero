"""Generate the offline microscope from actual scoped, pinned paths."""

from migrate import *


def extract():
    d = read(Z2 / "migration.gz")
    addresses = set()
    for probe in d["per_tree"]:
        addresses.update(probe["path"][:7])

    def inspect(ids):
        return json.loads(
            subprocess.check_output(
                [
                    "target/release/inspect",
                    V / "museum",
                    d["pin"],
                    *map(str, sorted(ids)),
                ]
            )
        )

    ns = inspect(addresses)
    inputs = inspect(
        {r["edges"][0]["target"] for r in ns.values() if r["label"] == "predicate"}
    )
    cols = []
    for i, rec in enumerate(d["per_tree"]):
        x = xrow(d["line"], i, 3)
        steps = []
        for n in rec["path"]:
            r = ns[str(n)]
            if r["label"] == "contribution":
                assert r["properties"]["units"] == rec["values"][0]
                break
            ob, left, right = r["edges"]
            key = inputs[str(ob["target"])]["properties"]["index"]
            t = r["properties"]["threshold"]
            edge = left if x[key] <= t else right
            steps.append([n, key, x[key], t, edge["id"], edge["target"]])
        assert [s[-1] for s in steps] == rec["path"][1 : len(steps) + 1]
        cols.append(
            dict(steps=steps, leaf=n, amount=rec["values"][0], score=rec["sum"])
        )
    return dict(
        cols=cols,
        line=d["line"],
        pin=d["pin"],
        without=d["edits"][0]["pin"],
        edge=d["edits"][0]["edit"]["id"],
    )


if __name__ == "__main__":
    save(Z2 / "trace.json", extract())
