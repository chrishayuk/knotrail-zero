"""Matched, irreversible permission forks. No solver or online lookahead."""

from pathlib import Path
import sys
from random import Random
import shutil
import hashlib
import subprocess

sys.path.insert(0, "foundation/consequences")
from base import digest, exclusion, mark, load, write, dest
from world import ask
from collect import fresh

sys.path.append(str(Path.cwd()))

lab = Path("work/permissions")
out = Path("foundation/permissions/results")
exe = lab / "native/branches"


def models():
    fits = {}
    for name in ("solo", "replica"):
        part = load(dest / f"{name}.gz")
        assert load(dest / f"{name}-seal.json") == {
            k: digest(v) for k, v in part.items()
        }
        fits.update(part)
    programs = [[]]
    refs = []
    for h in range(12):
        e = fits[str(h)]["model"]["entries"]
        paths = [0]
        for j, z in enumerate(e):
            if z["accepted"]:
                assert z["authority"]["execution"]
                paths.append(len(programs))
                programs.append(e[: j + 1])
        refs.append(paths)
    return programs, refs


def stage(program_set=None, binary=exe, receipt="pin.json", factorial=False):
    src = Path("work/consequences/native")
    n = binary.parent
    n.mkdir(exist_ok=True)
    for name, pin in load(dest / "native.json").items():
        f = src / name
        assert hashlib.sha256(f.read_bytes()).hexdigest() == pin
        shutil.copyfile(f, n / name)
    programs, refs = program_set or models()

    def rule(z):
        r = z["rule"]
        return str(
            (
                z["accepted"],
                r["parent"] if r["parent"] is not None else -1,
                r["feature"],
                r["cut"],
                r["above"],
                r["challenge"],
            )
        ).lower()

    (n / "rules.rs").write_text(
        "const RULES:&[&[Rule]]=&["
        + ",".join("&[" + ",".join(map(rule, p)) + "]" for p in programs)
        + "];"
    )
    f = n / "main.rs"
    driver = Path("foundation/permissions/branches.rs").read_text()
    if factorial:
        driver = (
            driver.split("fn main()")[0]
            + Path("foundation/permissions/feedback.rs").read_text()
        )
    f.write_text(f.read_text().split("fn main()")[0] + driver)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "branches",
        ],
        cwd=n,
        check=True,
    )
    write(
        out / receipt,
        dict(
            refs=refs,
            programs=digest(programs),
            source=hashlib.sha256(f.read_bytes()).hexdigest(),
        ),
    )


def prepare():
    seen = exclusion()
    for name in ("solo-lessons", "replica-lessons"):
        for cases in load(dest / f"{name}.gz").values():
            for row in cases:
                mark(seen, bytes.fromhex(row["id"]))
    for j in range(2):
        for name in ("matches", "once", "validation", "exam"):
            d = load(dest / f"{name}{j}.gz")
            for p in d.get("roots", d.get("paths")):
                mark(seen, p)

    def batch(seed, n):
        rng = Random(seed)
        return [bytes(fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(n)]

    for i, n in enumerate([128] * 4 + [256] * 2 + [512] * 2, 1):
        batch(69031200 + i, n)
    write(
        out / "starts.json",
        [batch(7410301 + i, n) for i, n in enumerate([128] * 4 + [512] * 2)],
    )

    return seen


def query(root, ids, limited=False, opp=1, binary=exe):
    raw = ask(
        [str(binary)],
        f"{root} {opp} {'limited' if limited else 'all'} " + " ".join(map(str, ids)),
    )
    data = []
    for line in raw.split(";"):
        row = []
        for v in line.split(","):
            path, *fields = v.split()
            row.append([path, *map(int, fields)])
        data.append(row)
    assert len(data) == 2 * len(ids)
    return [data[i : i + 2] for i in range(0, len(data), 2)]


def parity():
    _, refs = models()
    tests = 0
    for name, offset in [("once", 0), ("validation", 6)]:
        data = load(dest / f"{name}0.gz")
        for i, p in enumerate(data["roots"][:16]):
            pairs = query(bytes(p).hex(), [r[-1] for r in refs[offset : offset + 6]])
            for h, pair in enumerate(pairs, offset):
                for seat, seq in enumerate(pair):
                    for j, t in enumerate([min(1, len(seq) - 1), len(seq) - 1]):
                        assert seq[t][:2] + [t] == data["games"][str(h)][i][seat][j]
                        tests += 1
    print(tests, "recorded paths matched")
    write(out / "parity.json", {"tests": tests})


def run(k):
    pin = load(out / "pin.json")
    roots = load(out / "starts.json")[k]
    ids = list(range(len(models()[0]))) if k < 4 else [pin["refs"][11][-1]]
    stamp = digest([pin, roots, k, ids])
    rows = []
    for j in range(0, len(roots), 16):
        f = lab / f"chunk-{k}-{j}.gz"
        if not f.exists():
            group = []
            for root in roots[j : j + 16]:
                item = [root, query(root, ids, k >= 4)]
                if k >= 4 and len(rows) + len(group) < 128:
                    item.append(query(root, ids, True, 0))
                group.append(item)
            write(f, [stamp, group])
        tag, group = load(f)
        assert tag == stamp and [r[0] for r in group] == roots[j : j + 16]
        rows.extend(group)
        if len(rows) % 64 == 0:
            print(k, len(rows), flush=True)
    write(out / f"panel{k}.gz", rows)


if __name__ == "__main__":
    stage()
    prepare()
    parity()
    run(0)
