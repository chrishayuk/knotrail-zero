"""Compare label-producing ancestry with execution on frozen openings."""

from consumer import Path, item, reopen, save, use
from statistics import mean
import sys
import tempfile

sys.path.insert(0, "foundation/ancestry")
from origins import fetch, depths, arms, g, out
from examine import trial
from prospect import games, gain


def import_history(db, h):
    model = fetch(f"model{h}")
    records = []
    expected = {}
    ids = {}
    for k, n in sorted(model["nodes"].items(), key=lambda p: (-p[1]["t"], p[0])):
        i = len(records)
        ids[k] = i
        parents, producers = [], []
        for part in n["origin"]:
            if not part["labels"]:
                continue
            parent = ids[part["labels"][0]]
            # The first producer already carries the whole label suffix.
            assert model["nodes"][part["labels"][0]]["execute"] == part["labels"][1:]
            parents.extend(ids[j] for j in part["labels"])
            groups = sorted(set(n["direct"]).intersection(part["groups"]))
            expected[f"label-audit/{i}/{len(producers)}"] = sorted(
                part["direct_overlap"] + part["indirect_only"]
            )
            producers.append([parent, groups])
        definition = {
            name: n[name]
            for name in ("decision", "scope", "execute", "margin", "source", "origin")
        }
        records.append(
            item(
                definition,
                f"replay/{h}/{n['scope']}",
                parents=parents,
                origins=n["direct"],
                complete=True,
            )
            | dict(producers=producers)
        )
    data = reopen(db, records)
    assert data["audits"] == expected
    restored = {
        k: use(data["rows"][i], f"replay/{h}/{model['nodes'][k]['scope']}")
        for k, i in ids.items()
    }
    counts = {}
    for arm in arms[:-1]:
        first = model["paths"]["8"][arm][0]
        counts[arm] = sum(
            len(v)
            for k, v in data["audits"].items()
            if k.startswith(f"label-audit/{ids[first]}/")
        )
    assert counts == dict(reused=16, direct=16, ancestral=0, cross=0)
    return (
        model["paths"],
        restored,
        dict(
            pin=data["pin"],
            checks=len(expected),
            models=len(ids),
            depth8_overlap=counts,
        ),
    )


def replay():
    assessment = fetch("x0") + fetch("x1")
    effects = fetch("effects")
    q = g.load(out / "qualified.json")
    calibration = g.load(out / "calibration.json")
    receipts = []
    for h in range(6):
        with tempfile.TemporaryDirectory(dir="work") as root:
            paths, nodes, receipt = import_history(Path(root) / "ledger", h)
        print(h, receipt, flush=True)
        for d in map(str, depths):
            for arm in arms:
                keys = paths[d][arm]
                path = [nodes[k] for k in keys]
                assert all(n["execute"] == keys[i + 1 :] for i, n in enumerate(path))
                original = effects[d][h][arm]
                estimate = 100 * path[0]["margin"] / (16 * 24)
                active = True
                if arm == "prospective":
                    estimate, whole = gain(fetch(f"q{h}"), path)
                    active = whole > 0
                    assert active == q["histories"][h]["records"][d]["accepted"]
                assert (
                    active == original["admitted"] and estimate == original["estimate"]
                )
                per_root = []
                for opening in assessment:
                    rows = [trial(s, path) for s in games([opening])]
                    per_root.append([mean(v) for v in zip(*rows)])
                realised = 100 * mean(r[0] for r in per_root)
                assert abs(estimate - realised - original["optimism"]) < 1e-10
                if not active:
                    per_root = [[0] * 6 for _ in assessment]
                assert per_root == original["openings"]
        receipts.append(receipt)
    scores = {}
    for d in map(str, depths):
        scores[d] = {}
        for arm in arms:
            score = mean(r[arm]["optimism"] for r in effects[d])
            assert score == calibration[d][arm]["bias"]["average"]
            scores[d][arm] = score
    save("learn-ancestry", dict(histories=receipts, optimism_pp=scores))


if __name__ == "__main__":
    replay()
