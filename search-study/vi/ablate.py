"""Same native checkpoint, remove or restore just one acquisition edge."""

import tempfile
import shutil
import gzip
import sys
from pathlib import Path
from run import tool, prepare, parse
from data import w, out, read, snapshot, evidence, put, sha


def recover(k, live, fresh=False):
    if fresh:
        from follow import path, payload, dst

    def pick(m):
        return path(k, m) if fresh else snapshot(k, m, 32)

    initial = read(pick("P"))[0]
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        if live:
            raw, _ = payload(k, "P") if fresh else evidence(k, "P", 32)
            assert prepare(root, raw, "P")[0] == initial
            original = (root / "state").read_bytes()
        else:
            original = gzip.decompress(
                (
                    dst / f"entry-{k}.gz" if fresh else out / f"entry-{k}-P.gz"
                ).read_bytes()
            )
            shutil.copy2(w / "learn", root / "learn")
        if not fresh:
            assert sha(original) == read(out / f"reopen-{k}.json")["initial"]
        pairs = {}
        for branch, m in [("vi-cut", "A"), ("vi-retain", "P")]:
            (root / "state").write_bytes(original)
            text, _ = tool(root, branch, "state")
            parts = text.split("rewire ")[1:]
            after = parse(parts[-1][parts[-1].index("snapshot ") :])[0]
            assert (
                after["digest"] == initial["digest"]
                and after["loss"] == initial["loss"]
            )
            pins = []
            for goal in read(pick(m))[1:]:
                actual = parse(tool(root, "vi-step", "state", 1)[0])[0]
                # Graph hashes encode the changed ancestry. Every other field must match.
                for field in set(goal) - {"pin", "trials"}:
                    assert actual[field] == goal[field], (k, m, goal["tick"], field)
                assert [x[:4] for x in actual["trials"]] == [
                    x[:4] for x in goal["trials"]
                ]
                pins.append([actual["pin"], actual["digest"]])
            pairs[branch] = pins
        if not fresh:
            assert any(x[1] != y[1] for x, y in zip(*pairs.values()))
        print(
            k,
            "different downstream states",
            sum(x[1] != y[1] for x, y in zip(*pairs.values())),
            flush=True,
        )
        return pairs


if __name__ == "__main__":
    full = "all" in sys.argv
    if full:
        for k in (0, 6):
            shutil.copyfile(w / f"entry-{k}-P.gz", out / f"entry-{k}-P.gz")
    d = {str(k): recover(k, full) for k in (range(12) if full else [0, 6])}
    if full:
        put(out / "edge.json.gz", d)
    else:
        assert all(read(out / "edge.json.gz")[k] == r for k, r in d.items())
