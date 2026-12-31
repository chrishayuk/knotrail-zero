"""Standalone audit from tracked receipts. Standard Python and rustc only."""

import gzip
import json
import subprocess
import tempfile
import hashlib
from pathlib import Path
import measure
from zipfile import ZipFile

here = Path(__file__).resolve().parent
data = here / "results"


def load(name):
    raw = (data / name).read_bytes()
    return json.loads(gzip.decompress(raw) if name.endswith(".gz") else raw)


def fingerprint(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def run(exe, lines):
    return subprocess.check_output([exe], input="".join(lines), text=True).splitlines()


def compile_one(path, exe, disc=False):
    subprocess.run(
        [
            "rustc",
            "-C",
            "codegen-units=1",
            "--edition=2021",
            "-O",
            *(["--cfg", "disc"] if disc else []),
            path,
            "-o",
            exe,
        ],
        check=True,
    )


def alarm(model, x):
    if x is None:
        return False
    active = set()
    result = False
    for i, e in enumerate(model["entries"]):
        r = e["rule"]
        if not e["accepted"] or (r["parent"] is not None and r["parent"] not in active):
            continue
        if (x[r["feature"]] > r["cut"]) == r["above"]:
            active.add(i)
            if e["authority"]["execution"]:
                result = r["challenge"]
    return result


def check(panel, root, models, summary):
    g = panel[0]
    d = load(panel + ".gz")
    roots = d["roots"]
    ends = roots["ends"]
    assert len(ends) == 512 and len(roots["starts"]) == 128
    assert fingerprint(roots) == load("resume-inputs.json")[panel + "-panel.json"]
    proofs = d["proofs"]
    wins = {}
    for key, rows in proofs.items():
        lines = [
            bytes(p).hex() + " " + stream + "\n"
            for p, (_, stream) in zip(ends, rows, strict=True)
        ]
        values = list(map(int, run(root / g, lines)))
        assert values == [flag for flag, _ in rows]
        wins[key] = {i for i, v in enumerate(values) if v}
    out = d["outcomes"]
    links = d["proof_map"]
    for name in ("base", "first", "alternative"):
        assert set(out[name]) == wins[links[name]]
    prior = load("prior-report.gz")
    base = set(out["base"])
    for name, keys in links.items():
        if not isinstance(keys, list):
            continue
        if "-" in name:
            task, mode = name.split("-")
            steps = [prior[task + "-" + panel[1]][mode]]
        else:
            steps = out[name]
        last = ever = base
        for key, t in zip(keys, steps, strict=True):
            current = wins[key]
            assert current - last == set(t["acquired"] + t["recovered"])
            assert current - ever == set(t["acquired"]) and last - current == set(
                t["lost"]
            )
            assert last & current == set(t["held"])
            assert current - base == set(
                t["gained_from_base"]
            ) and base - current == set(t["lost_from_base"])
            last = current
            ever = ever | current
    optimum = d["optimal"]["values"]
    raw = run(root / (g + "-optimal"), [" ".join(map(str, p)) + "\n" for p in ends])
    assert [dict(v.split("=") for v in row.split()) for row in raw] == [
        {k: str(b) for k, b in rec.items()} for rec in optimum
    ]
    if g == "o":
        raw = run(root / "audit", ["solve " + bytes(p).hex() + "\n" for p in ends])
        assert [
            dict(zip(parts[::2], map(int, parts[1::2])))
            for parts in map(str.split, raw)
        ] == optimum
    s = d["signals"]
    for i, row in enumerate(s["rows"]):
        y = row["probes"]
        assert y == out["probes"][i] and row["path"] == ends[i]
        assert row["actions"] == [
            bytes.fromhex(proofs[links[k]][i][1])[0] for k in ("base", "alternative")
        ]
        a, b = [i in out[k] for k in ("base", "alternative")]
        assert (a, b) == (row["a"], row["b"])
        assert row["strict"] == (b if sum(y[1::2]) > sum(y[::2]) else a)
        assert row["strict"] == (i in out["strict"])
        assert (not a or min(y[::2]) == 1) and (not b or min(y[1::2]) == 1)
        possible = max(optimum[i].values()) == 1
        assert (not a and possible) == (
            i in d["optimal"]["cases"].get("avoidable", {}).get("ids", [])
        )
    for h, sel in enumerate(s["selections"]):
        model = models[f"{g}{h}-refute.json"]["programs"][-1]
        assert [
            i for i, row in enumerate(s["rows"]) if alarm(model, row["features"])
        ] == sel["alarm"]
        assert len(sel["confidence"]) == len(sel["alarm"])
    count = 0
    for rival, section in d["matches"].items():
        lines = []
        expected = []
        for key, pairs in section["records"].items():
            for start, pair in zip(roots["starts"], pairs, strict=True):
                assert len(pair) == 2
                for seat, (line, v) in enumerate(pair):
                    assert line.startswith(
                        "".join(map(str, start)) if g == "c" else bytes(start).hex()
                    )
                    lines.append(g + " " + line + "\n")
                    expected.append(v * (-1) ** seat)
        assert list(map(int, run(root / "audit", lines))) == expected
        count += len(lines)
        for name, key in d["game_map"].items():
            scores = [
                50 + 25 * sum(v for _, v in pair) for pair in section["records"][key]
            ]
            assert section["scores"][name]["pairs"] == scores

    def local_read(name):
        if name == panel + "-diagnosis.gz":
            return s
        if name == panel + "-avoidable.gz":
            return d["optimal"]
        return d["matches"][name[3:-5]]["scores"]

    measure.read = local_read
    assert measure.signals(panel) == {
        k: v for k, v in summary.items() if k not in d["matches"]
    }
    for rival in d["matches"]:
        assert measure.contest(panel, rival) == summary[rival]
    print(
        panel,
        len(proofs) * 512,
        "policy verdicts,",
        count,
        "terminal games, 512 exact roots verified",
    )


def lessons(models):
    hashes = load("resume-inputs.json")
    with ZipFile(data / "lessons.zip") as z:
        assert len(z.namelist()) == 288
        for name in z.namelist():
            assert hashlib.sha256(z.read(name)).hexdigest() == hashes[name]
        for prefix in (g + str(h) for g in "co" for h in range(6)):
            for kind, indices in (
                ("discovery", range(16)),
                ("qualification", range(16, 24)),
            ):
                rows = [
                    r
                    for i in indices
                    for r in json.loads(gzip.decompress(z.read(f"{prefix}-{i:02}.gz")))
                ]
                assert len(rows) == 64 * len(indices)
                for mode in ("distilled", "flat", "incremental", "refute"):
                    targets = []
                    for row in rows:
                        if mode == "incremental":
                            targets.append(row)
                        else:
                            y = row["outcomes"]
                            bit = (
                                min(y[::2]) <= 0
                                if mode == "refute"
                                else sum(y[1::2]) > sum(y[::2])
                            )
                            targets.append(
                                dict(row, outcomes=[int(not bit), int(bit)] * 6)
                            )
                    tag = hashlib.sha256(
                        json.dumps(targets, sort_keys=True).encode()
                    ).hexdigest()
                    for step in models[f"{prefix}-{mode}.json"]["steps"]:
                        assert step["evidence"][int(kind == "qualification")].endswith(
                            "@" + tag
                        )
                        assert step["accepted"] == (step["qualification"]["net"] > 0)
    print("All teaching block hashes and trial evidence identifiers verified")


def main():
    assert __debug__
    models = load("exports.gz")
    assert len(models) == 48
    lessons(models)
    assert {k: fingerprint(m) for k, m in models.items()} == load("sealed.json")
    assert json.loads(
        (here / "Agreement.html")
        .read_text()
        .split("const r=", 1)[1]
        .split(",get=id", 1)[0]
    ) == load("example.json")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        compile_one(here.parent / "cup/audit.rs", root / "audit")
        for g in "co":
            compile_one(here.parent / "two/verify.rs", root / g, g == "o")
            compile_one(here / "optimal.rs", root / (g + "-optimal"), g == "o")
            for j in ("0", "1"):
                check(g + j, root, models, load("summary.gz")[g + j])
    print("All receipts passed")


if __name__ == "__main__":
    main()
