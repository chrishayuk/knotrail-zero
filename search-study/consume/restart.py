"""Continue identical graph learning with and without the old prediction chain."""

from shared_v import res, work, store, digest, table
from train import call, pack, section
from external import position
from catalog import check
import tempfile
import struct
import gzip
import shutil
import json
from pathlib import Path


def blocks():
    for f in ("random", "shift"):
        for part in range(16):
            lines = []
            for row in gzip.open(res / f"single-{f}-{part}.gz", "rt"):
                p, rest = row.split(" ", 1)
                a, b = position(p)
                # Only move indices enter the adapters. No evaluation is used in fitting.
                ms = sorted(map(int, rest.split("|")[0].split()[::2]))
                lines.append(
                    (f"0 0 {a} {b} " + " ".join(f"{m} 0" for m in ms)).encode()
                )
            yield lines


def refresh(k):
    records = sorted(
        [
            r
            for r in gzip.decompress((res / f"more-{k}.gz").read_bytes()).splitlines()
            if len(r.split()) >= 8
        ],
        key=lambda r: int(r.split()[0]),
    )
    n = sum(int(r.split()[0]) < 192 for r in records)
    return pack(k, records) + section(struct.pack("<I", n))


def terms(db, a):
    return [
        list(map(int, line.split())) for line in call("use-show", db, a).splitlines()
    ]


def normalized(text):
    out = []
    for line in text.splitlines():
        op, arm, *data = line.split()
        if op != "parent":
            data.pop()
        out.append([op, *data])
    return out


def learn(k):
    source = work / f"survey-{k}.sqlite"
    arm = "learned-chain"
    with tempfile.TemporaryDirectory(dir=work) as d:
        copy = Path(d) / "original"
        shutil.copyfile(source, copy)
        brief = Path(d) / "packed"
        meta = call("use-slice", copy, arm, brief)
        file = res / f"checkpoint-{k}.sqlite.gz"
        if not file.exists():
            store(
                file.name, gzip.compress(brief.read_bytes(), compresslevel=6, mtime=0)
            )
        saved = Path(d) / "unpacked"
        saved.write_bytes(gzip.decompress(file.read_bytes()))
        dbs = [(copy, arm), (saved, "main")]
        obs = Path(d) / "observations"
        restored = Path(d) / "reopened"
        log = [meta]
        fitted = {}
        for phase in ["start", "offline", "later"]:
            if phase == "later":
                data = Path(d) / "data"
                data.write_bytes(refresh(k))
                for db, branch in dbs:
                    log.append(call("use-refresh", db, branch, data))
                data.unlink()
            if phase != "start":
                result = [call("use-step", db, branch, 6) for db, branch in dbs]
                log.extend(result)
                assert normalized(result[0]) == normalized(result[1])
            original, model = [terms(*args) for args in dbs]
            assert original == model
            fitted[phase] = model
            if phase == "start":
                assert model == json.loads((res / f"survey-{k}-chain.json").read_text())
            print("restarted", k, phase, len(model), flush=True)
            if phase == "offline":
                shutil.copyfile(saved, restored)
                dbs[1] = (restored, "main")
        store(f"resumed-{k}.json", json.dumps(fitted, sort_keys=True) + "\n")
        store(f"resumed-{k}.txt", "".join(log))
        # Only after learning has finished, inspect the start and end checkpoints.
        checks = 0
        for lines in blocks():
            obs.write_bytes(pack(k, lines))
            for db, branch in dbs:
                dest = Path(d) / "result"
                call("use-test", db, branch, obs, dest, "induced")
                if db == copy:
                    ref = dest.read_bytes()
                else:
                    assert ref == dest.read_bytes()
            checks += (len(ref) - 8 * len(lines)) // 4
        return [
            k,
            int(meta.split()[-1]),
            file.stat().st_size,
            source.stat().st_size,
            checks,
            *[len(terms) for terms in fitted.values()],
        ]


def run():
    check()
    summary = []
    for k in range(3):
        summary.append(learn(k))
        print(summary[-1], flush=True)
    store(
        "restart-lock.json",
        json.dumps({p.name: digest(p) for p in res.glob("resumed-*")}, sort_keys=True)
        + "\n",
    )
    table(
        "restart.csv",
        "stream nodes gzip source_bytes final_scores start offline later",
        summary,
    )


if __name__ == "__main__":
    run()
