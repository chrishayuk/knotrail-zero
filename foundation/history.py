"""Convert disposable copies and run the actual historical programs, then Learn."""

from pathlib import Path
import gzip
import hashlib
import json
import struct
import subprocess
import sys
import tempfile

sys.path.insert(0, "search-study/viii")
from restore import Repo, suffix, source, bits, pack, prev, dest, read, verify, state
from run import parse

binary = Path("target/debug/examples/foundation")
converter = Path("work/convert/release/knotrail-convert")
study = Path("search-study")


def call(*args, data=None):
    return subprocess.check_output([binary, *args], text=True, input=data).strip()


def paired(ids, a, b):
    rows = [list(zip(ids, values, strict=True)) for values in [a, b]]
    return json.loads(call("qualify", data=json.dumps(rows)))


def convert(path, folder):
    folder.mkdir()
    old = folder / "legacy"
    old.write_bytes(gzip.decompress(path.read_bytes()))
    report = json.loads(
        subprocess.check_output([converter, "--repository", old, folder / "state"])
    )
    assert (
        not report["commits_left_in_old_file"]
        and not report["sessions_left_in_old_file"]
    )
    assert not report["tables_left_in_old_file"] and not report["part_left_in_old_file"]
    return sum(p.stat().st_size for p in folder.glob("state*")), old.stat().st_size


def priority(root):
    src = study / "vi/results"
    sizes = [convert(src / "single/entry.gz", root / str(i)) for i in range(4)]
    result = json.loads(call("vi", root))
    assert result["control_replay_exact"] and result["withheld_replay_exact"]
    for arm, ref in [("control", "K1"), ("withheld", "A")]:
        trajectory = read(src / f"confirm/h0-{ref}.gz")
        trace = result[arm]
        assert trace["initial"]["output"] == trajectory[0]["digest"]
        for step, expected in zip(trace["steps"], trajectory[1:3], strict=True):
            (actual,) = parse(step["result"].pop("trace"))
            for field in [
                "offer",
                "terms",
                "selected",
                "digest",
                "loss",
                "share",
                "hits",
            ]:
                assert actual[field] == expected[field], (field, arm)
            assert actual["pin"] == step["result"]["pin"]
            step["result"].update(
                {k: actual[k] for k in ("digest", "offer", "selected")}
            )
    assert result["control"]["end"]["output"] != result["withheld"]["end"]["output"]
    return result, sizes[0]


def position(root):
    case = read(prev / "cuts/joint.gz")
    assert case["root"] == 296
    rows = []
    for board, (ms, _) in case["records"].items():
        x, y = bits(board, case["side"])
        rows.append(("0 0 %d %d " % (x, y) + " ".join(f"{m} 1" for m in ms)).encode())
    hist = source(9)["hist"]
    original = read(dest / "restoration.json")
    events = []
    for event, key, idx in [
        ("original", "original", 0),
        ("refit", "without", 3),
        ("restore", "original", 0),
        ("replay", "before", 0),
    ]:
        folder = root / event
        convert(dest / f"{key}.knotrail.gz", folder)
        r = Repo(folder)
        snap = r.sense("vi-show")
        assert call("pin", r.file) == snap["pin"]
        if key == "before":
            assert snap == state(hist[1])
            assert suffix(r, 9, hist[1]) == list(
                zip(source(9)["before"][1:], hist[2:], strict=True)
            )
        (folder / "probe").write_bytes(pack(10, rows))
        r.call("vi-check", "probe", "answer")
        data = (folder / "answer").read_bytes()
        n = 0
        for ms, scores in case["records"].values():
            observed = list(struct.unpack_from("<" + "i" * len(ms), data, 4 * n))
            assert observed == scores[idx::5]
            n += len(ms)
        assert len(data) == n * 4 + 8 * len(rows)
        record = dict(
            event=event,
            tip=call("pin", r.file),
            scores=n,
            states=len(rows),
            digest=hashlib.sha256(data).hexdigest(),
        )
        assert record == {
            k: v for k, v in original[len(events)].items() if k != "input"
        }
        events.append(record)
    verify(case)
    return events


def authority():
    # Confirmation is read only after the historical judge was frozen.
    src = study / "xiii/results"
    d = read(src / "c-2-out.gz")
    inputs = read(src / "c-2-input.gz")
    result = {}
    for group, count in [("roots", 16384), ("games", 8192), ("challenge", 2048)]:
        ids = [f"{group}/{i}/{x[0]}/{x[1]}" for i, x in enumerate(inputs[group])]
        assert len(ids) == count
        if group == "games":
            result[group] = paired(ids, *[[row[j] for row in d[group]] for j in [0, 7]])
        else:
            key = 2 if group == "roots" else 1
            result[group] = paired(
                ids, *[[int(r[j][key]) for r in d[group]["proof"]] for j in [1, 8]]
            )
    assert (result["roots"]["improved"], result["roots"]["degraded"]) == (36, 12)
    assert (result["challenge"]["improved"], result["challenge"]["degraded"]) == (
        40,
        11,
    )
    assert round(50 + result["games"]["net"] * 25 / 8192, 2) == 51.08
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="work") as folder:
        vi, sizes = priority(Path(folder))
        result = dict(vi=vi, viii=position(Path(folder)), xiii=authority())
    print("Converted VI, including packs, versus original", sizes)
    path = Path("work/history.json")
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    frozen = Path("foundation/results/history.json")
    if frozen.exists():
        assert frozen.read_bytes() == path.read_bytes()
    print(
        "Verified VI priority replay, VIII position 296 and XIII paired confirmation."
    )
