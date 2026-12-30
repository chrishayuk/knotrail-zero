"""Read-only replication from archived teaching, graph operations and seeded openings.

No teacher executable or original work directory needed. An empty work/vi will
be populated by prepare.py before this script runs. Refuse to update results.
"""

import sys
import tempfile
from pathlib import Path
from data import read, split, sha, w
from follow import partition, path, dst, payload
from run import prepare, tool, parse
from paths import replay
from examine import play
from confirm import verify


def fit(k, arm):
    gold = read(path(k, arm))
    raw, meta = payload(k, arm)
    assert meta["input"] == read(dst / "costs.json.gz")[path(k, arm).name]["input"]
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        m = "source" if arm == "prior" else arm
        first, _ = prepare(root, raw, m)
        assert first == gold[0]
        for expected in gold[1:]:
            assert {f.name for f in root.iterdir()} == {"learn", "state"}
            step = parse(tool(root, "vi-step", "state", 1)[0])[0]
            assert expected == step, (k, m, step["tick"])
    return gold


def check(k, ref):
    fit(k, "prior")
    models = {}
    for arm in ["P", "A"]:
        trained = fit(k, arm)
        models[arm + ".2"] = trained[2]["terms"]
        assert replay(k, arm) == ref[k][arm]
    with tempfile.TemporaryDirectory(dir=w) as d:
        roots = read(dst / f"o-{k}.gz")
        play(k, models, Path(d), roots, list(models), 62010001 + 256 * k)
        a = read(Path(d) / f"games-{k}.gz")
    gold = read(dst / f"games-{k}.gz")
    selected = [gold["names"].index(m) for m in a["names"]]
    assert a["rows"] == [[row[j] for j in selected] for row in gold["rows"]]
    print("OK", k, "512 games", sha(str(a["rows"]).encode()), flush=True)


if __name__ == "__main__":
    verify()
    split()
    partition(True)
    partition(False)
    ref = read(dst / "parity.json.gz")
    for k in range(36):
        if (
            "all" in sys.argv
            or str(k) in sys.argv
            or len(sys.argv) == 1
            and k in (0, 18)
        ):
            check(k, ref)
