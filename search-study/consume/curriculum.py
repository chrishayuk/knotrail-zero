"""Disentangle teaching quantity, search horizon and continued offline revision."""

import json
import shutil
import gzip
import struct
import subprocess
import tempfile
from pathlib import Path
from shared_v import res, work, store, digest
from train import call, section, pack
from restart import terms
from collections import defaultdict


def generate():
    src = work / "half"
    src.mkdir(exist_ok=True)
    for p in (work / "more").glob("*.rs"):
        shutil.copyfile(p, src / p.name)
    script = src / "selfplay.rs"
    original = script.read_text()
    capture = """
                    assert_eq!(play.sims,1024);
                    while search.sims < 512 { search.simulate(); }
                    print!("half {} {} {} {}", first_game + i as u32, game.ply(&s),s.mine,s.theirs);
                    for (m,n,_) in search.moves(){print!(" {m} {n}");}
                    println!();
                    search.run();
    """
    assert original.count("                    search.run();") == 1
    script.write_text(original.replace("                    search.run();", capture))
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "play",
        ],
        cwd=src,
        check=True,
    )
    for k in range(3):
        f = f"half-{k}.gz"
        gold = gzip.decompress((res / f"more-{k}.gz").read_bytes())
        if not (res / f).exists():
            lines = subprocess.check_output(
                [src / "play", "teacher", str(k)]
            ).splitlines(keepends=True)
            assert b"".join(s for s in lines if not s.startswith(b"half ")) == gold
            half = defaultdict(list)
            for s in lines:
                if s.startswith(b"half "):
                    half[tuple(s.split()[1:5])].append(s[5:])
            aligned = b"".join(
                half[tuple(s.split()[:4])].pop(0) for s in gold.splitlines()
            )
            assert not any(half.values())
            store(f, gzip.compress(aligned, mtime=0))
        for a, b in zip(
            gold.splitlines(),
            gzip.decompress((res / f).read_bytes()).splitlines(),
            strict=True,
        ):
            left, right = a.split(), b.split()
            assert left[:4] == right[:4] and left[4::2] == right[4::2]
            x = list(map(int, left[5::2]))
            y = list(map(int, right[5::2]))
            assert (
                sum(x) == 1023
                and sum(y) == 511
                and all(i >= j for i, j in zip(x, y, strict=True))
            )
        print("same paths", k, flush=True)


def data(k, amount, source):
    raw = gzip.decompress((res / f"{source}-{k}.gz").read_bytes()).splitlines()
    lines = sorted(
        [
            r
            for r in raw
            if len(r.split()) >= 8 and not amount <= int(r.split()[0]) < 192
        ],
        key=lambda r: int(r.split()[0]),
    )
    n = sum(int(r.split()[0]) < 192 for r in lines)
    assert {int(r.split()[0]) for r in lines} == set(range(amount)) | set(
        range(192, 256)
    )
    return pack(k, lines) + section(struct.pack("<I", n))


def fit(k):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        p = Path(tmp) / "begin"
        p.write_bytes(gzip.decompress((res / f"checkpoint-{k}.sqlite.gz").read_bytes()))
        off = Path(tmp) / "middle"
        shutil.copyfile(p, off)
        source = json.loads((res / f"resumed-{k}.json").read_text())
        log = [call("use-step", off, "main", 6)]
        assert terms(off, "main") == source["offline"]
        models = dict(start=source["start"], offline=source["offline"])
        test = Path(tmp) / "trial"
        obs = Path(tmp) / "visits"
        for name, origin, n, level in [
            ("offline12", off, 0, None),
            ("half96", off, 96, "half"),
            ("half192", off, 192, "half"),
            ("full96", off, 96, "more"),
            ("full192", off, 192, "more"),
            ("early6", p, 192, "more"),
        ]:
            shutil.copyfile(origin, test)
            log.append(f"branch {name}\n")
            if n:
                obs.write_bytes(data(k, n, level))
                log.append(call("use-refresh", test, "main", obs))
                obs.unlink()
            log.append(call("use-step", test, "main", 6))
            models[name] = terms(test, "main")
            if name == "full192":
                assert models[name] == source["later"]
            if name == "early6":
                log.append(call("use-step", test, "main", 6))
                models["early12"] = terms(test, "main")
            print(k, name, len(models[name]), flush=True)
        store(f"course-{k}.json", json.dumps(models, sort_keys=True) + "\n")
        store(f"course-{k}.txt", "".join(log))


if __name__ == "__main__":
    generate()
    for k in range(3):
        fit(k)
    store(
        "course-lock.json",
        json.dumps(
            {p.name: digest(p) for p in res.glob("course-[012].*")}, sort_keys=True
        )
        + "\n",
    )
