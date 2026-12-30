"""Prepare three new curricula. After conversion all continuation is from the saved graph."""

from shared_v import res, work, store, digest, prev, table
from rebuild import evidence
from train import call, pack, section, parameters
from restart import terms
from pathlib import Path
import subprocess
import tempfile
import shutil
import struct
import gzip
import json
import sys


def record():
    root = work / "replication"
    root.mkdir(exist_ok=True)
    for f in (work / "port").glob("*.rs"):
        shutil.copyfile(f, root / f.name)
    src = root / "channels.rs"
    body = src.read_text()
    assert body.count("784006 + k as u64") == 1
    src.write_text(body.replace("784006 + k as u64", "952311 + k as u64"))
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "session",
        ],
        cwd=root,
        check=True,
    )
    for k in range(3):
        file = f"independent-{k}.gz"
        if not (res / file).exists():
            data = subprocess.check_output([root / "session", "teacher", str(k)])
            store(file, gzip.compress(data, mtime=0))
        print("recorded", k, flush=True)


def lessons(k):
    return gzip.decompress((res / f"independent-{k}.gz").read_bytes()).splitlines()


def make(k):
    records = sorted(
        [s for s in lessons(k) if len(s.split()) >= 8], key=lambda r: int(r.split()[0])
    )
    assert set(int(s.split()[0]) for s in records) == set(range(128))
    assert all(sum(map(int, r.split()[5::2])) == 511 for r in records)
    n = sum(int(s.split()[0]) < 96 for s in records)
    return pack(k, records) + section(parameters()) + section(struct.pack("<I", n))


def fit(k):
    if (res / f"induced-{k}.json").exists():
        return
    with tempfile.TemporaryDirectory(dir=work) as d:
        src, repo, db, trial = [
            Path(d) / s for s in ("inputs", "repository", "initial", "trial")
        ]
        repo.write_bytes(
            gzip.decompress((prev / f"review-{k}-chain.sqlite.gz").read_bytes())
        )
        src.write_bytes(make(k))
        call("use-init", repo, src)
        src.write_bytes(evidence(k))
        log = call("use-survey", repo, src)
        assert [s for s in log.splitlines() if s.startswith("row ")] == [
            s
            for s in (res / f"survey-{k}.txt").read_text().splitlines()
            if s.startswith("row ")
        ]
        store(f"induced-source-{k}.txt", log)
        src.unlink()
        header = call("use-slice", repo, "learned-chain", db)
        logs = [header]
        for j in range(24):
            q = call("use-step", db, "main", 1)
            logs.append(q)
            if q.splitlines()[-1].split()[3] == "99":
                break
        stop = int(logs[-1].splitlines()[-1].split()[3] == "99")
        print("pause", k, j + 1, stop, flush=True)
        file = f"pause-{k}.sqlite.gz"
        if not (res / file).exists():
            store(file, gzip.compress(db.read_bytes(), mtime=0))
        models = {"stalled": terms(db, "main")}
        for arm in ["library", "atomic"]:
            trial.write_bytes(gzip.decompress((res / file).read_bytes()))
            logs.append(call("use-menu", trial, "main", arm))
            assert terms(trial, "main") == models["stalled"]
            logs.append(call("use-step", trial, "main", 6))
            models[arm] = terms(trial, "main")
            assert models[arm][: len(models["stalled"])] == models["stalled"]
            print(k, arm, len(models[arm]), flush=True)
        store(f"induced-{k}.txt", "".join(logs))
        store(f"induced-{k}.json", json.dumps(models, sort_keys=True) + "\n")


def lock():
    stats = []
    locked = {}
    for k in range(3):
        for group, stem in enumerate(["plateau", "induced"]):
            x = json.loads((res / f"{stem}-{k}.json").read_text())
            for ext in ("txt", "json"):
                f = res / f"{stem}-{k}.{ext}"
                locked[f.name] = digest(f)
            log = (res / f"{stem}-{k}.txt").read_text().splitlines()
            final = [
                s.split()
                for s in log[
                    : next(i for i, t in enumerate(log) if t.startswith("menu"))
                ]
                if s.startswith("commit")
            ]
            first = next((int(row[2]) + 1 for row in final if row[3] == "99"), 0)
            base = {t[0] for t in x["stalled"]}
            stats.append(
                [
                    group,
                    k,
                    first,
                    len(base),
                    len(x["atomic"]),
                    len(x["library"]),
                    sum(t[4] in base for t in x["library"]),
                    sum(t[4] > 0 and t[4] not in base for t in x["library"]),
                ]
            )
        for p in [res / f"pause-{k}.sqlite.gz", res / f"independent-{k}.gz"]:
            locked[p.name] = digest(p)
    table(
        "discovery.csv",
        "group fit first_hold base atomic library prior_gate new_gate",
        stats,
    )
    store("induced-lock.json", json.dumps(locked, sort_keys=True) + "\n")


if __name__ == "__main__":
    if "record" in sys.argv:
        record()
    else:
        for k in range(3):
            fit(k)
        lock()
