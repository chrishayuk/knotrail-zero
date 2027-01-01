"""Frozen three-stream adapter. All decisions are backed by paired continuations."""

import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

exe = Path("target/debug/examples/foundation")
study = Path("search-study/xii")
games = {"c": "ConnectFour", "o": "Othello"}


def digest(b):
    return hashlib.sha256(b).hexdigest()


def panel(g, index):
    name = f"results/{g}-train{index}.gz"
    data = (study / name).read_bytes()
    assert (
        f"{digest(data)}  ./{name}" in (study / "SHA256SUMS").read_text().splitlines()
    )
    rows = []
    for a, b, _, p, q, features, outcomes in json.loads(gzip.decompress(data))["rows"]:
        rows.append(
            dict(
                id=f"{a}/{b}",
                actions=[p, q],
                features=[round(v * 1_000_000) for v in features],
                outcomes=outcomes,
            )
        )
    assert len(rows) == 768
    return dict(game=games[g], source=name + "@" + digest(data), rows=rows)


def run(db, op, *args, data=None, fail=False):
    r = subprocess.run(
        [exe, op, db, *map(str, args)],
        input=json.dumps(data),
        capture_output=True,
        text=True,
    )
    if fail:
        assert r.returncode == 1, (op, r.stderr)
        return
    if r.returncode:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)


def evaluate(program, rows):
    decisions = []
    scores = []
    for row in rows:
        active = []
        switch = False
        for e in program["entries"]:
            r = e["rule"]
            v = row["features"][r["feature"]]
            hit = e["accepted"] and ((v > r["cut"]) == r["above"])
            if r["parent"] is not None:
                hit = hit and active[r["parent"]]
            active.append(hit)
            if hit and e["authority"]["execution"]:
                switch = r["challenge"]
        decisions.append(row["actions"][switch])
        y = row["outcomes"]
        delta = sum(
            w * (y[2 * i + 1] - y[2 * i]) for i, w in enumerate([2, 2, 1, 1, 1, 1])
        )
        scores.append(delta if switch else 0)
    return decisions, scores


def check(db, assessment, *pin):
    result = run(db, "inspect", *pin, data=assessment)
    moves, scores = evaluate(result["program"], assessment["rows"])
    assert moves == result.pop("actions")
    result["actions_sha256"] = digest(bytes(moves))
    q = result["qualification"]
    assert q["net"] == sum(scores) and q["gross_gain"] == sum(max(0, s) for s in scores)
    assert q["improved"] == sum(s > 0 for s in scores) and q["degraded"] == sum(
        s < 0 for s in scores
    )
    return result


def test(g, root):
    source = dict(discovery=panel(g, 0), qualification=panel(g, 1))
    db = root / "live" / "state"
    db.parent.mkdir()
    run(
        root / "bad",
        "begin",
        data=dict(discovery=source["discovery"], qualification=source["discovery"]),
        fail=True,
    )
    begin = run(db, "begin", data=source)
    stream = []
    for i in range(10):
        if i == 5:
            shutil.copytree(db.parent, root / "restored")
        step = run(db, "step")
        assert step["base"] == (stream[-1]["revision"] if i else begin)
        stream.append(step)
    resumed = root / "restored" / "state"
    for step in stream[5:]:
        assert run(resumed, "step") == step
    size = sum(f.stat().st_size for f in db.parent.iterdir())
    # Arm selection has ended. No output from this panel goes back to discovery.
    test = panel(g, 2)
    final = check(db, test)
    assert check(resumed, test) == final
    assert check(db, test, begin)["qualification"]["equal"] == 768
    run(db, "inspect", "0" * 64, data=test, fail=True)
    run(db, "inspect", data=source["qualification"], fail=True)
    for s in stream:
        prior = check(db, test, s["base"])
        attempted = check(db, test, s["trial"])
        after = check(db, test, s["revision"])
        want = attempted if s["accepted"] else prior
        assert after["actions_sha256"] == want["actions_sha256"]
        before = evaluate(prior["program"], source["qualification"]["rows"])[1]
        trial = evaluate(attempted["program"], source["qualification"]["rows"])[1]
        assert sum(trial) - sum(before) == s["qualification"]["net"]
        assert s["accepted"] == (sum(trial) > sum(before))
        s["held_out"] = after["qualification"]
    ablations = []
    for i, s in enumerate(stream):
        if not s["accepted"]:
            run(db, "change", i, "true", "true", fail=True)
            continue
        run(db, "change", i, "false", "true")
        assert check(db, test)["actions_sha256"] == final["actions_sha256"]
        run(db, "change", i, "true", "false")
        masked = check(db, test)
        assert masked["program"]["entries"][i]["authority"] == {
            "discovery": True,
            "execution": False,
        }
        ablations.append(dict(index=i, without_scoring=masked["qualification"]))
        run(db, "change", i, "true", "true")
        assert check(db, test)["program"] == final["program"]
        assert check(db, test)["actions_sha256"] == final["actions_sha256"]
    assert check(db, test, final["pin"]) == final
    print(
        g,
        "accepted",
        len(ablations),
        "of",
        len(stream),
        final["qualification"],
        flush=True,
    )
    return (
        dict(
            initial=begin,
            steps=stream,
            final=final,
            ablations=ablations,
            test=test["source"],
        ),
        size,
    )


if __name__ == "__main__":
    start = time.monotonic()
    out = {}
    for g in games:
        with tempfile.TemporaryDirectory(dir="work") as root:
            report, size = test(g, Path(root))
            print("Repository including private trials", size, "bytes")
            out[g] = report
    result = json.dumps(out, sort_keys=True, indent=2) + "\n"
    Path("work/cycle.json").write_text(result)
    frozen = Path("foundation/results/cycle.json")
    if frozen.exists():
        assert frozen.read_text() == result
    print("Elapsed seconds", round(time.monotonic() - start, 3))
