"""Run actual VI interventions and gate VIII archive access by cold grants."""

from consumer import Path, item, reopen, save, use, json
import hashlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, "foundation")
import history


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def priority(root, reference):
    src = Path("search-study/vi/results/single/entry.gz")
    records = []
    for key, promote in (("control", True), ("withheld", False)):
        scope = f"VI/h0/two-block/{key}"
        ledger = reopen(
            root / (key + ".db"),
            [
                item(
                    dict(index=[3, 16], archive=sha(src)),
                    scope,
                    execute=False,
                    promote=promote,
                )
            ],
        )
        row = ledger["rows"][0]
        assert row["overlap"] is None and not row["execute"]
        history.convert(src, root / key)

        def native(op, *args):
            return subprocess.check_output(
                ["work/vi/learn", op, root / key / "state", *args], text=True
            )

        ref = reference[key]
        initial = native("vi-show").splitlines()[0].split()
        assert initial[2:4] == [ref["initial"][k] for k in ("pin", "output")]
        if row["promote"]:
            assert use(row, scope, "promote") == dict(index=[3, 16], archive=sha(src))
            native("vi-retain")
        else:
            native("vi-cut")
        assert native("vi-show").splitlines()[0].split()[3] == initial[3]
        steps = []
        for step in ref["steps"]:
            (actual,) = history.parse(native("vi-step", "1"))
            result = {k: actual[k] for k in step["result"]}
            assert result == step["result"]
            steps.append(result["digest"])
        records.append(
            dict(ledger=ledger["pin"], initial=initial[3], promote=promote, steps=steps)
        )
    assert records[0]["initial"] == records[1]["initial"]
    assert records[0]["steps"][-1] != records[1]["steps"][-1]
    return records


def restoration(root, reference):
    original = history.dest
    names = ["original", "without", "before"]
    scope = "VIII/h9/296/exhaustive-reply"
    ledger = reopen(
        root / "archive.db",
        [
            item(dict(key=k, digest=sha(original / f"{k}.knotrail.gz")), scope)
            for k in names
        ],
    )
    # Limit the original verifier's inputs to the exact archives cleared
    # for this replay. The original database files remain immutable.
    dest = root / "permitted"
    dest.mkdir()
    shutil.copyfile(original / "restoration.json", dest / "restoration.json")
    for row in ledger["rows"]:
        result = use(row, scope)
        name = result["key"] + ".knotrail.gz"
        shutil.copyfile(original / name, dest / name)
        assert sha(dest / name) == result["digest"]
    history.dest = dest
    try:
        events = history.position(root)
    finally:
        history.dest = original
    assert events == reference
    assert events[0]["digest"] != events[1]["digest"]
    for e in events[2:]:
        assert all(e[k] == events[0][k] for k in ("digest", "tip"))
    return dict(ledger=ledger["pin"], events=events)


if __name__ == "__main__":
    receipt = Path("work/history.json").read_bytes()
    assert receipt == Path("foundation/results/history.json").read_bytes()
    ref = json.loads(receipt)
    with tempfile.TemporaryDirectory(dir="work") as d:
        save(
            "learn-history",
            dict(
                vi=priority(Path(d), ref["vi"]), viii=restoration(Path(d), ref["viii"])
            ),
        )
