"""Run the already specified lifetime screening control on the earlier paired starts."""

from data import out, read, put, sha
from follow import lab, payload, cpu, dst, path
from run import tool, prepare, parse
from examine import play
from confirm import matches
from outcomes import payoff
from measure import interval
from ledger import cpu as charge
from statistics import mean
from pathlib import Path
import tempfile
import sys

folder = out / "screen"
folder.mkdir(exist_ok=True)


def train(k):
    t = cpu()
    raw, meta = payload(k, "A")
    meta.update(assembly=cpu() - t, cycle=[])
    with tempfile.TemporaryDirectory(dir=lab) as d:
        root = Path(d)
        a, meta["init"] = prepare(root, raw, "G")
        assert a["digest"] == read(path(k, "A"))[0]["digest"]
        seq = [a]
        for i in range(2):
            assert {f.name for f in root.iterdir()} == {"learn", "state"}
            text, spent = tool(root, "vi-step", "state", 1)
            b = parse(text)[0]
            assert b["n"] == 64 and b["loss"] <= seq[-1]["loss"]
            seq.append(b)
            meta["cycle"].append(spent + [(root / "state").stat().st_size])
        put(folder / f"{k}.gz", seq)
        put(lab / f"screen-{k}.json", meta)


def fit():
    hashes = {}
    for k in range(36):
        f = folder / f"{k}.gz"
        if not f.exists() or not (lab / f"screen-{k}.json").exists():
            train(k)
        hashes[f.name] = sha(f.read_bytes())
    put(folder / "freeze.json", hashes)
    if not (folder / "costs.json.gz").exists():
        put(
            folder / "costs.json.gz",
            [read(lab / f"screen-{k}.json") for k in range(36)],
        )


def exam():
    assert len(read(folder / "freeze.json")) == 36
    for name, v in read(folder / "freeze.json").items():
        assert sha((folder / name).read_bytes()) == v
    for k in range(36):
        cost = lab / f"screen-play-{k}.json"
        if not cost.exists():
            g = {"G": read(folder / f"{k}.gz")[-1]["terms"]}
            stats = play(
                k, g, folder, read(dst / f"o-{k}.gz"), ["G"], 62010001 + 256 * k
            )
            put(cost, stats)
    if not (folder / "assessment-costs.json").exists():
        put(
            folder / "assessment-costs.json",
            [read(lab / f"screen-play-{k}.json") for k in range(36)],
        )
    matches(folder, 36, dst)


def compare():
    d = read(folder / "margins.json.gz")
    base = read(dst / "margins.json.gz")
    score = [mean(payoff(d[str(k)]["G"])) for k in range(36)]
    print(
        "G",
        interval(score, 100),
        "mean incremental CPU",
        mean(map(charge, read(folder / "costs.json.gz"))),
    )
    results = {}
    for m in ["A.2", "P.2", "S.2"]:
        delta = [mean(payoff(base[str(k)][m])) - score[k] for k in range(36)]
        results[m] = [interval(x, 100) for x in (delta[:18], delta[18:], delta)]
        print(m, "minus G", results[m])
    put(folder / "comparisons.json", results)


if __name__ == "__main__":
    if "fit" in sys.argv:
        fit()
    if "exam" in sys.argv:
        exam()
    if "report" in sys.argv:
        compare()
