"""Reacquire both games using the frozen producer and Learn's durable grants."""

from consumer import Path, call, json, save
import shutil
import sys
import tempfile

sys.path.insert(0, "foundation")
import cycle


def step(db, game):
    return call("step", db, json.dumps(cycle.games[game]))


def run(root, game):
    expected = json.loads(Path("foundation/results/cycle.json").read_text())[game]
    source = dict(discovery=cycle.panel(game, 0), qualification=cycle.panel(game, 1))
    live = root / "live"
    live.mkdir()
    db = live / "state"
    assert cycle.run(db, "begin", data=source) == expected["initial"]
    results = []
    for i, ref in enumerate(expected["steps"]):
        if i == 5:
            shutil.copytree(live, root / "copy")
        row = step(db, game)
        if i >= 5:
            assert row == step(root / "copy" / "state", game)
        # Native pins change once Learn events coexist with game definitions.
        for key in ref.keys() - {"base", "trial", "revision", "held_out"}:
            assert row[key] == ref[key], (game, i, key)
        assert row["overlap"] == ([source["qualification"]["source"]] if i else None)
        results.append(row)
        print(game, i, row["accepted"], flush=True)
    assessment = cycle.panel(game, 2)
    for ref, row in zip(expected["steps"], results, strict=True):
        actual = cycle.check(db, assessment, row["revision"])
        assert actual["qualification"] == ref["held_out"]
    final = cycle.check(db, assessment)
    assert final == cycle.check(root / "copy" / "state", assessment)
    assert final.pop("pin") == results[-1]["revision"]
    assert final == {k: v for k, v in expected["final"].items() if k != "pin"}
    # A legacy mask edit outside the ledger must fail closed before nomination.
    i = next(i for i, r in enumerate(results) if r["accepted"])
    cycle.run(db, "change", i, "false", "true")
    import subprocess
    from consumer import exe

    bad = subprocess.run(
        [exe, "step", db, json.dumps(cycle.games[game])], capture_output=True
    )
    assert bad.returncode and b"unqualified programme change" in bad.stderr
    return dict(steps=results, held_out=final, resumed=5, stale_mask_refused=True)


if __name__ == "__main__":
    report = {}
    for game in cycle.games:
        with tempfile.TemporaryDirectory(dir="work") as d:
            report[game] = run(Path(d), game)
    save("learn-training", report)
