"""Verify retained evidence without retraining, external weights or a solver."""

import csv
import json
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import runpy
import subprocess
import sys
import zipfile

here = Path("search-study/iii")
records = here / "records"
compose = records / "compose"
ref = runpy.run_path("scripts/cup-audit.py")
assert __debug__


def check(script, *args):
    print(script, *args, flush=True)
    subprocess.run([sys.executable, here / script, *args], check=True)


def rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def check_kit():
    with zipfile.ZipFile(here / "zero-discovery.zip") as z:
        entries = z.namelist()
        index = z.read("zero-discovery/SHA256SUMS").decode().splitlines()
        names = []
        for row in index:
            digest, name = row.split()
            assert Path(name).name == name
            name = "zero-discovery/" + name
            names.append(name)
            assert sha(z.read(name)) == digest
        assert sorted(names + ["zero-discovery/SHA256SUMS"]) == sorted(entries)
    print("verified archive members", len(entries))


def games():
    games = defaultdict(list)
    starts = {}
    for row in rows(compose / "games.csv"):
        k = int(row["id"])
        key = row["opponent"], row["player"]
        assert len(games[key]) == k
        game = row["game"]
        assert starts.setdefault(k // 2, game[:6]) == game[:6]
        points = int(row["points_twice"])
        assert ref["check_game"](k, game, 2 - points, starts) == points
        games[key].append(points)
    assert len(starts) == len(set(starts.values())) == 128
    assert len(games) == 22
    for row in rows(compose / "matches.csv"):
        pts = games.pop((row["opponent"], row["player"]))
        assert len(pts) == 256
        assert [pts.count(x) for x in [2, 1, 0]] == [int(row[x]) for x in "WDL"]
        assert ref["interval"](ref["score"](pts)) == [
            float(row[x]) for x in ["pct", "lo", "hi"]
        ]
    assert not games
    print("5,632 full games checked")


def proofs():
    p = defaultdict(dict)
    for row in rows(compose / "proofs.csv"):
        player, s = row["arm"], row["position"]
        assert s not in p[player] and 0 < int(row["calls"]) <= 4096
        p[player][s] = row["outcome"]
        if row["outcome"] == "W":
            assert not row["refutation"]
        else:
            who = ref["winner"](s + row["refutation"])
            assert row["outcome"] == ("D" if who is None else "L")
            assert who != len(s) % 2
    assert len(p) == 11
    baseline = {k for k, v in p["entry"].items() if v == "W"}
    for r in rows(compose / "retention.csv"):
        a = p[r["arm"]]
        assert len(a) == 384 and a.keys() == p["entry"].keys()
        current = {k for k, v in a.items() if v == "W"}
        assert [
            len(current),
            len(current & baseline),
            len(current - baseline),
            len(baseline - current),
        ] == [int(r[k]) for k in ["wins", "retained", "restored", "lost"]]
    print("all recorded refutations and guarantee counts checked")


def think():
    folder = records / "think"
    manifest = (folder / "freeze.txt").read_text().splitlines()
    assert manifest[-1].split()[0] == sha((folder / "models.json").read_bytes())
    forest = json.loads((folder / "models.json").read_text())["benefit"]
    assert (folder / "clock.model").read_text() == "".join(
        f"{len(t)}\n" + "".join(" ".join(map(str, row)) + "\n" for row in t)
        for t in forest
    )
    chosen = {}
    for r in (folder / "selected.txt").read_text().splitlines():
        name, method, bits = r.split()
        assert set(bits) <= {"0", "1"}
        chosen[name, method] = bits
    cohorts = defaultdict(Counter)
    for row in rows(folder / "allocation.csv"):
        name, method = row["population"], row["method"]
        n = int(row["n"])
        if (name, method) in chosen:
            assert len(chosen[name, method]) == n and chosen[name, method].count(
                "1"
            ) == int(row["selected"])
        if method in ["even", "random", "unstable", "change", "visit_gap", "benefit"]:
            cohorts[name][int(row["total_sims"])] += 1
    assert len(cohorts) == 3 and all(
        len(t) == 1 and max(t.values()) == 6 for t in cohorts.values()
    )
    assert len(list(rows(folder / "exceptions.csv"))) == 291
    print("locked model, choice counts and budget identities checked")


check_kit()
games()
proofs()
think()
check("direct.py")
check("pool.py")
check("witness.py")
for budget in [[], ["256"], ["1024"]]:
    check("reversi_audit.py", *budget)
check("probe.py", "audit")
check("confirm.py")
check("cross.py")
check("remove.py")
check("refit.py")
check("inspect_terms.py")
if "pretransfer" not in sys.argv:
    check("generalise.py")
if "preclock" not in sys.argv:
    check("controls.py", "audit")
    check("score.py", "audit")
print("Offline audit passed")
