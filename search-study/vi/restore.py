"""Independent isolated reopen, access ablation, parametric parity with qualification."""

from data import out, w, read, put, records, evidence, snapshot, pack, sha
from run import tool, prepare, parse, ARMS
from examine import scores
import tempfile
import shutil
import sys
import numpy as np
from pathlib import Path


def compare(k, paths, examples, report, base):
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        shutil.copy2(w / "learn", root / "learn")
        panel = {m: read(snapshot(k, m, n))[-1]["terms"] for m, n in paths}
        rows, values, masks, _ = scores(k, panel, examples, base)
        (root / "obs").write_bytes(pack(base, examples))
        for j, (m, n) in enumerate(paths):
            file = w / f"{k}-{m}-{n}.db"
            shutil.copyfile(file, root / "state")
            tool(root, "vi-check", "state", "obs", "raw")
            v = (root / "raw").read_bytes()
            z = np.concatenate([a[:, j] for a in values])
            assert np.array_equal(z, np.frombuffer(v, "<i4", len(z))), (k, m, n)
            assert np.array_equal(
                np.array(masks, dtype="<u8"), np.frombuffer(v[4 * len(z) :], "<u8")
            )
            report.append([k, m, n, len(rows), len(z), sha(v)])


def reopen(k):
    raw, _ = evidence(k, "P", 32)
    answer = read(snapshot(k, "P", 32))
    baseline = read(snapshot(k, "A", 32))
    with tempfile.TemporaryDirectory(dir=w) as d:
        root = Path(d)
        start, _ = prepare(root, raw, "P")
        assert start == answer[0] and start["digest"] == baseline[0]["digest"]
        original = (root / "state").read_bytes()
        text, _ = tool(root, "vi-retain", "state")
        parts = text.split("rewire ")[1:]
        assert len(parts) == 2
        for s in parts:
            assert parse(s[s.index("snapshot ") :])[0]["digest"] == start["digest"]
        first = []
        branch = []
        for j in range(2):
            text, _ = tool(root, "vi-step", "state", 1)
            changed = parse(text)[0]
            assert changed["terms"] == answer[j + 1]["terms"]
            assert changed["digest"] == answer[j + 1]["digest"]
            assert changed["offer"] == answer[j + 1]["offer"]
            branch.append(changed["pin"])
        (root / "state").write_bytes(original)
        old = b""
        for j in range(10):
            if j == 5:
                old = (root / "state").read_bytes()
                (root / "state").unlink()
                # A new filename and directory. Copy no teaching records or sidecars.
                new = root / "elsewhere"
                new.mkdir()
                shutil.copy2(root / "learn", new / "learn")
                (new / "state").write_bytes(old)
                root = new
            text, _ = tool(root, "vi-step", "state", 1)
            changed = parse(text)[0]
            assert changed == answer[j + 1]
            first.append(changed["pin"])
        return dict(
            history=k,
            initial=sha(original),
            halfway=sha(old),
            replay=first,
            restored=branch,
            intervention=[x.splitlines()[0] for x in parts],
        )


if __name__ == "__main__":
    report = []
    for k in range(12):
        if str(k) not in sys.argv and "all" not in sys.argv:
            continue
        test = records(k, "qualify")[:24] + records(k, "learn")[-24:]
        compare(k, [(m, 32) for m in ARMS], test, report, k + 1)
        compare(k, [("source", 36)], records(k, "hold")[:48], report, k)
        put(out / f"reopen-{k}.json", reopen(k))
        print("match", k, sum(r[4] for r in report), flush=True)
    if "all" in sys.argv:
        put(out / "parity.json.gz", report)
