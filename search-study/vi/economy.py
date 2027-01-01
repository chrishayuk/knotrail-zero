"""Controlled teaching conditions and feature libraries for the lifetime study."""

import gzip
import struct
import subprocess
import sys
import shutil
import tempfile
from pathlib import Path
from run import tool, parse
from data import w, out, key, put, freeze, sha, read, section, table_raw, pack
from follow import lab, dst, cpu
from qualify_offline import dest

home = w / "payback"
result = out / "payback"
home.mkdir(exist_ok=True)
result.mkdir(exist_ok=True)
players = ["A", "F", "F14", "Q14", "R", "S", "G"]


def build():
    root = home / "teacher"
    root.mkdir(exist_ok=True)
    for source in Path("work/consume/port").glob("*.rs"):
        shutil.copyfile(source, root / source.name)
    file = root / "channels.rs"
    text = file.read_text()
    pos = text.index("pub fn teacher(k:")
    old, text = text[:pos], text[pos:]
    first = text.index("    let raw")
    start = """    let mut game_seeds=vec![];
    if k>=24 {
        for panel in 0..48{
            let mut rng=Rng::of(64003001+k as u64,15,panel);
            let mut s=ENV.start();
            for _ in 0..8{
                let ms=ENV.moves(&s);
                let choices=ms.as_slice();
                assert!(!choices.is_empty());
                s=ENV.play(&s,choices[rng.below(choices.len())]);
            }
            game_seeds.push(s);
        }
    }
"""
    text = text[:first] + start + text[first:]
    for a, b in [
        ("games: 128,", "games: 48,"),
        ("sims: 512,", "sims: if k<24 {384}else{768},"),
        ("784006 + k as u64", "64001001 + k as u64"),
        ("        &[],", "        &game_seeds,"),
    ]:
        assert text.count(a) == 1
        text = text.replace(a, b)
    file.write_text(old + text)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            "main.rs",
            "-o",
            "learn",
        ],
        cwd=root,
        check=True,
    )


def teacher(k):
    f = result / f"teacher-{k}.gz"
    g = home / f"teacher-{k}.json"
    if f.exists() and g.exists():
        assert sha(f.read_bytes()) == read(g)["sha"]
        return
    text, (spent, peak, elapsed) = tool(home / "teacher", "teacher", k)
    raw = text.encode()
    if f.exists():
        assert gzip.decompress(f.read_bytes()) == raw
    else:
        freeze(f, gzip.compress(raw, mtime=0))
    rows = [list(map(int, line.split())) for line in raw.splitlines()]
    sims = 384 if k < 24 else 768
    assert {r[0] for r in rows} == set(range(48)) and all(
        sum(r[5::2]) == sims - 1 for r in rows
    )
    put(
        g,
        dict(
            seed=64001001 + k,
            budget=sims,
            positions=len(rows),
            simulations=sims * len(rows),
            cpu=spent,
            peak=peak,
            elapsed=elapsed,
            sha=sha(f.read_bytes()),
        ),
    )
    print(k, sims, spent, flush=True)


def partition():
    seen = {
        tuple(map(int, s.split())) for s in (lab / "all-avoid").read_text().splitlines()
    }
    for folder, count in [(dst, 36), (dest, 12)]:
        for stem in ["end.json"] + [f"o-{k}" for k in range(count)]:
            for _, a, b in read(folder / (stem + ".gz")):
                seen.add(key(a, b))
    for lo, hi, group in [(0, 32, "teach"), (32, 48, "check")]:
        for k in range(48):
            data = gzip.decompress((result / f"teacher-{k}.gz").read_bytes())
            keep = []
            for line in data.splitlines():
                g, _, a, b, *pairs = map(int, line.split())
                if not lo <= g < hi or len(pairs) < 4:
                    continue
                q = key(a, b)
                if q in seen:
                    continue
                seen.add(q)
                keep.append(line)
            missing = set(range(lo, hi)) - {int(row.split()[0]) for row in keep}
            if missing:
                print(
                    "No unique non-forced observations",
                    k,
                    group,
                    sorted(missing),
                    flush=True,
                )
            assert len(missing) <= 1 and keep
            freeze(home / f"{k}-{group}.txt", b"\n".join(keep) + b"\n")
    freeze(home / "avoid", "".join(f"{a} {b}\n" for a, b in sorted(seen)))


def priority(m):
    if m in ["G", "S", "A"]:
        return b""
    name = "placebo" if m == "Q14" else "prior"
    pairs = list(
        dict.fromkeys(
            (a, b) for _, a, b, *_ in read(dst / f"h0-{name}.gz")[-1]["terms"]
        )
    )
    assert len(pairs) == (14 if m == "Q14" else 19)
    return bytes(x for pair in pairs[: 14 if m.endswith("14") else 19] for x in pair)


def material(k, m):
    train, private = [
        (home / f"{k}-{g}.txt").read_bytes().splitlines() for g in ["teach", "check"]
    ]
    raw = pack(k + 1, train + private) + b"".join(
        map(
            section,
            [
                struct.pack("<I", len(train)),
                struct.pack("<I", 64002001 + k),
                table_raw(k + 1),
                priority(m),
                b"",
                b"",
            ],
        )
    )
    return raw, len(train), len(private), sum((len(r.split()) - 4) // 2 for r in train)


def fit(k, m):
    target = result / f"{k}-{m}.gz"
    profile = home / f"{k}-{m}.json"
    if target.exists() and profile.exists():
        return
    time = cpu()
    data, n, q, choices = material(k, m)
    method = {"F": "P", "F14": "P", "Q14": "P", "R": "random"}.get(m, m)
    meta = dict(
        assembly=round(cpu() - time, 6),
        private=q,
        teaching=n,
        actions=choices,
        input=sha(data),
        cycle=[],
        screen=[],
    )
    with tempfile.TemporaryDirectory(dir=home) as d:
        root = Path(d)
        shutil.copy2(w / "learn", root / "learn")
        (root / "raw").write_bytes(data)
        _, init = tool(root, "vi-init", "state", method, "raw")
        (root / "raw").unlink()
        text, load = tool(root, "vi-show", "state")
        track = parse(text)
        meta["init"] = [init, load]
        for i in range(2):
            assert set(r.name for r in root.iterdir()) == {"learn", "state"}
            text, c = tool(root, "vi-step", "state", 1)
            row = parse(text)[0]
            assert row["n"] == (1056 if m == "S" else 64)
            assert row["loss"] <= track[-1]["loss"]
            track.append(row)
            meta["cycle"].append([*c, (root / "state").stat().st_size])
            meta["screen"].append((n + 15 - i * 7) // 16 if m == "G" else 0)
        put(target, track)
        put(profile, meta)


def lock():
    items = {}
    costs = {}
    for k in range(48):
        assert len(set(read(result / f"{k}-{m}.gz")[0]["digest"] for m in players)) == 1
        for p in [f"{k}-{m}" for m in players] + [f"teacher-{k}"]:
            f = result / (p + ".gz")
            items[f.name] = sha(f.read_bytes())
            costs[p] = read(home / (p + ".json"))
    items["donor"] = sha((dst / "h0-prior.gz").read_bytes())
    items["placebo"] = sha((dst / "h0-placebo.gz").read_bytes())
    put(result / "freeze.json", items)
    if not (result / "costs.json.gz").exists():
        put(result / "costs.json.gz", costs)


if __name__ == "__main__":
    if "build" in sys.argv:
        build()
    if "generate" in sys.argv:
        for k in range(48):
            teacher(k)
    if "split" in sys.argv:
        partition()
    if "fit" in sys.argv:
        for k in range(48):
            for m in players:
                fit(k, m)
            print("fit", k, flush=True)
        lock()
