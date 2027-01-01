"""Read-only post-run accounting from frozen exports and pre-exam teaching records."""

from qualification import check_seal, games, histories, methods, frozen, load, lab
from learners import teach, cycle
from collections import Counter
import json


def audit():
    check_seal()
    report = {}
    for g in games:
        counts = Counter()
        seen = set()
        for h in range(histories):
            for m in methods:
                r = load(frozen(g, h, m))
                program = r["programs"][-1]
                assert cycle.run(lab / f"{g}{h}-{m}" / "state", "export", g) == program
                assert len(program["entries"]) == len(r["steps"])
                counts[m + "_attempted"] += len(r["steps"])
                counts[m + "_accepted"] += sum(t["accepted"] for t in r["steps"])
                counts[m + "_nonempty"] += int(any(t["accepted"] for t in r["steps"]))
            for name, panel in teach(g, h, "incremental").items():
                for row in panel["rows"]:
                    assert row["id"] not in seen
                    seen.add(row["id"])
                    y = row["outcomes"]
                    d = sum(y[1::2]) - sum(y[::2])
                    counts[name] += 1
                    counts[
                        name
                        + (
                            "_challenger"
                            if d > 0
                            else "_tied" if d == 0 else "_incumbent"
                        )
                    ] += 1
        report[g] = dict(counts)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    audit()
