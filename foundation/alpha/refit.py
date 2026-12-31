"""Reconstruct the six Foundation 2 net-benefit histories, including coexistence parents."""

import gzip
import subprocess
from tempfile import TemporaryDirectory
from acquire_games import step, cycle
from consumer import json, Path, digest, save, exe, call


def fit(root, game, number):
    src = Path("foundation/two/results")
    key = f"{game}{number}"
    teaching = json.loads(gzip.decompress((src / (key + ".gz")).read_bytes()))
    reference = json.loads((src / (key + "-net.json")).read_text())
    db = root / "state"
    arg = json.dumps(cycle.games[game])
    assert cycle.run(db, "begin", data=teaching) == reference["steps"][0]["base"]
    assert call("export", db, arg) == reference["models"][0]
    pins = []
    for i, expected in enumerate(reference["steps"]):
        actual = step(db, game)
        for k in expected.keys() - {"base", "trial", "revision"}:
            assert actual[k] == expected[k], (key, i, k)
        pins.append(actual["revision"])
        assert call("export", db, arg) == reference["models"][i + 1]
    if len(pins) < 10:
        stop = subprocess.run([exe, "step", db, arg], capture_output=True)
        assert stop.returncode and b"no improving untried predicate" in stop.stderr
        assert call("read", db)["pin"] == pins[-1]
    count = sum(s["accepted"] for s in reference["steps"])
    print(key, len(pins), count, flush=True)
    return dict(pins=pins, accepted=count, models=digest(reference["models"]))


if __name__ == "__main__":
    results = {}
    for g in ("o", "c"):
        for j in range(3):
            with TemporaryDirectory(dir="work") as d:
                results[f"{g}{j}"] = fit(Path(d), g, j)
    save("learn-refit", results)
