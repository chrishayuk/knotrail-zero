"""Portable receipt replay with Python and rustc. No learning or external models."""

from pathlib import Path
import tempfile
import hashlib
import json
import subprocess
from metrics import load
import gzip

folder = Path(__file__).resolve().parent


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def build(target, source, flags=()):
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            *flags,
            folder.parent / source,
            "-o",
            target,
        ],
        check=True,
    )


def tree(exe, paths, seq):
    q = "".join(
        bytes(p).hex() + " " + t[1] + "\n" for p, t in zip(paths, seq, strict=True)
    )
    result = list(map(int, subprocess.check_output([exe], input=q, text=True).split()))
    assert result == [v[0] for v in seq]
    return {i for i, v in enumerate(result) if v}


def board36(exe):
    data = folder.parent / "night/results"
    old = json.loads(gzip.decompress((data / "o0.gz").read_bytes()))
    case = json.loads((data / "example.json").read_text())
    assert case["path"] == old["roots"]["ends"][36]
    assert [x["next"] for x in case["left"][:3]] == [6, 1, 61]
    assert [x["next"] for x in case["right"][:3]] == [6, 1, 47]
    for k, expected in [("base", 0), ("alternative", 1)]:
        flag, stream = old["proofs"][old["proof_map"][k]][36]
        assert flag == expected and bytes.fromhex(stream)[0] == 6
        assert bool(tree(exe, [case["path"]], [[flag, stream]])) == expected
    print("Board 36 G1 agreement, A refuted, B certified")


def fires(model, x):
    active = set()
    result = False
    for i, e in enumerate(model["entries"]):
        r = e["rule"]
        if not e["accepted"] or r["parent"] not in active | {None}:
            continue
        if (x[r["feature"]] > r["cut"]) == r["above"]:
            active.add(i)
            if e["authority"]["execution"]:
                result = r["challenge"]
    return result


def verify_panel(j, exe, audit, fits):
    p = load(f"panel{j}.gz")
    assert len(p["paths"]) == len(p["signals"]) == 512
    wins = {k: tree(exe, p["paths"], seq) for k, seq in p["proofs"].items()}
    for k, r in p["models"].items():
        assert set(r["wins"]) == wins[r["key"]]
    q = "".join("solve " + bytes(path).hex() + "\n" for path in p["paths"])
    checks = subprocess.check_output([audit], input=q, text=True).splitlines()
    a, b = (set(p["models"][k]["wins"]) for k in ("A", "B"))
    for i, (s, line) in enumerate(zip(p["signals"], checks, strict=True)):
        z = line.split()
        assert dict(zip(z[::2], map(int, z[1::2]))) == s["optimal"]
        assert (i in b - a) == bool(s["split"])
        assert i not in a or min(s["y"][::2]) == 1
        assert i not in b or min(s["y"][1::2]) == 1
    for name, ids in p["predictions"].items():
        h, mode = name[-1], name[:-1]
        model = fits[f"{h}-{mode}"]["model"]
        assert ids == [
            i
            for i, s in enumerate(p["signals"])
            if (mode not in ("strict", "neutral") or s["moves"][0] != s["moves"][1])
            and fires(model, s["x"])
        ]
        if mode in ("relative", "repair"):
            role = "commit" if mode == "relative" else "repairs"
            assert (a - set(ids)) | (b & set(ids)) == set(p["models"][role + h]["wins"])
    print("Panel", j, len(wins) * 512, "policy verdicts and 512 minimax roots")


def games(audit):
    package = load("guided.gz")
    pin = load("guided-pin.json")
    starts = [bytes(r["root"]).hex() for r in package["commit"]]
    assert len(set(starts)) == 128 and pin["parity"] == 128 and pin["budget"] == 2000
    records = []
    for role, rows in package.items():
        assert len(rows) == 128
        for i, r in enumerate(rows):
            assert r["role"] == role and r["pin"] == pin["pin"] and r["index"] == i
            assert len(r["pair"]) == 2 and bytes(r["root"]).hex() == starts[i]
            for seat, (line, val, log) in enumerate(r["pair"]):
                assert len(log) + len(r["root"]) == len(line) // 2
                assert line.startswith(starts[i])
                records.append((line, val * (-1) ** seat))
                assert all(0 <= step[4] <= step[1] for step in log)
                if role in ("literal", "commit"):
                    assert sum(step[3] > 0 for step in log) <= 1
    print(len(records), "Guided games")
    for group in load("direct.gz").values():
        assert len(group) == 6
        for pairs in group:
            assert len(pairs) == 128
            for start, pair in zip(starts, pairs):
                assert len(pair) == 2
                for seat, (line, v) in enumerate(pair):
                    assert line.startswith(start)
                    records.append((line, v * (-1) ** seat))
    expected = [v for _, v in records]
    raw = subprocess.check_output(
        [audit], input="".join("o " + line + "\n" for line, _ in records), text=True
    )
    assert list(map(int, raw.split())) == expected
    print(len(records), "terminal records verified across both tracks")


def witness_check(j, exe):
    p = load(f"panel{j}.gz")
    data = load(f"witness{j}.gz")
    assert len(p["paths"]) == len(data) == 512
    a, b = (
        tree(exe, p["paths"], p["proofs"][p["models"][k]["key"]]) for k in ("A", "B")
    )
    sets = {}
    for mode in ("hold", "reset", "retain"):
        seq = [d["trials"][mode] for d in data]
        wins = sets[mode] = tree(exe, p["paths"], seq)
        assert a <= wins
        for row, s, trial in zip(data, p["signals"], seq):
            assert row["tapes"][""] == s["y"]
            prefix_choices = {}
            for prefix, old, new in trial[2]:
                # The policy on entry must be the most recent choice
                # on this branch. A forced pass inherits it unchanged.
                prior = next(
                    (
                        prefix_choices[prefix[:n]]
                        for n in range(len(prefix) - 4, -1, -4)
                        if prefix[:n] in prefix_choices
                    ),
                    0,
                )
                assert old == prior
                default = old if mode == "retain" else 0
                y = row["tapes"][prefix]
                assert len(y) == 12
                flip = any(
                    u <= 0 < v for u, v in zip(y[default::2], y[1 - default :: 2])
                )
                assert new == default ^ int(flip)
                prefix_choices[prefix] = new
            if mode == "hold":
                assert len(trial[2]) == 1
    assert sets["hold"] <= sets["retain"]
    if j == 1:
        assert 429 in sets["retain"] - sets["reset"]
        assert data[429]["tapes"]["3f00"] == [1] * 12
    print(
        j,
        len(a),
        len(b),
        *[len(sets[k]) for k in ("hold", "reset", "retain")],
        "new outside both",
        len(sets["retain"] - (a | b)),
        "retain only",
        len(sets["retain"] - sets["reset"]),
        "reset only",
        len(sets["reset"] - sets["retain"]),
    )


if __name__ == "__main__":
    assert __debug__
    fits = load("fits.gz")
    assert len(fits) == 42 and {k: digest(f) for k, f in fits.items()} == load(
        "all-sealed.json"
    )
    for f in fits.values():
        for i, t in enumerate(f["steps"]):
            assert t["base"] == f["pins"][i] and t["revision"] == f["pins"][i + 1]
            q = t["qualification"]
            assert t["accepted"] == (
                q["net"] > 0 and q["improved"] + q["degraded"] >= 8
            )
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        build(root / "proof", "two/verify.rs", ["--cfg", "disc"])
        build(root / "audit", "cup/audit.rs")
        board36(root / "proof")
        for j in range(2):
            verify_panel(j, root / "proof", root / "audit", fits)
        for j in range(3):
            witness_check(j, root / "proof")
        games(root / "audit")
