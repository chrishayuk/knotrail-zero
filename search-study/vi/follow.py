"""New training panel. Only anonymous canonical board keys cross the study boundary."""

from data import w, out, read, put, freeze, sha, pack, table_raw, section, key
from fresh_streams import lab, dst
from run import tool, prepare, parse
from pathlib import Path
import sys
import resource
import time
import random
import tempfile
import struct
import gzip

targets = "A P random single S Q T C B K K1 Minus R3 Freq".split()
donors = ["prior", "placebo"]
arms = donors + ["tiny"] + targets


def path(k, m):
    return dst / f"h{k}-{m}.gz"


def seen():
    used = {
        tuple(map(int, row.split())) for row in (w / "avoid").read_text().splitlines()
    }
    for f in ["opening", "end"]:
        for _, a, b in read(out / (f + ".json.gz")):
            used.add(key(a, b))
    return used


def rows(k, g):
    return (lab / f"{g}-{k}.txt").read_bytes().splitlines()


def partition(past):
    used = (
        seen()
        if past
        else {
            tuple(map(int, row.split()))
            for row in (lab / "prior-avoid").read_text().splitlines()
        }
    )
    stages = (
        [(0, 36, "donor"), (36, 48, "hold")]
        if past
        else [(0, 32, "learn"), (32, 48, "qualify"), (48, 64, "sealed")]
    )
    source = "past" if past else "later"
    for lo, hi, g in stages:
        for k in range(36):
            raw = gzip.decompress((dst / f"{source}-{k}.gz").read_bytes())
            keep = []
            for row in raw.splitlines():
                j, _, a, b, *mc = map(int, row.split())
                if not lo <= j < hi or len(mc) < 4:
                    continue
                pair = key(a, b)
                if pair in used:
                    continue
                used.add(pair)
                keep.append(row)
            assert set(int(r.split()[0]) for r in keep) == set(range(lo, hi))
            freeze(lab / f"{g}-{k}.txt", b"\n".join(keep) + b"\n")
        print(g, len(used), flush=True)
    name = "prior-avoid" if past else "all-avoid"
    freeze(lab / name, "".join(f"{a} {b}\n" for a, b in sorted(used)))


def visits(items, rng):
    for row in items:
        u = list(map(int, row.split()))
        v = u[5::2]
        rng.shuffle(v)
        u[5::2] = v
        yield " ".join(map(str, u)).encode()


def payload(k, m):
    old = m in donors
    base = k + int(not old)
    n = 36 if old else 2 if m == "tiny" else 32
    train = [r for r in rows(k, "donor" if old else "learn") if int(r.split()[0]) < n]
    test = rows(k, "hold" if old else "qualify")
    if m == "placebo":
        rng = random.Random(62005001 + k)
        train = list(visits(train, rng))
        test = list(visits(test, rng))
    raw = pack(base, train + test)
    directory = weights = b""
    if m in ("P", "Q", "random", "C", "B", "T"):
        source = "tiny" if m == "T" else "placebo" if m == "Q" else "prior"
        last = read(path(k, source))[-1]
        if m == "T":
            directory = bytes(v for t in last["offer"] for v in t[:2])
        elif m != "B":
            directory = bytes(v for t in last["terms"] for v in t[1:3])
        if m in ("C", "B"):
            weights = b"".join(
                struct.pack("<4i", a, b, gate, coef)
                for _, a, b, gate, _, coef in last["terms"]
            )
    if m in ("K", "K1", "Minus", "R3", "Freq"):
        library = read(dst / "library.json.gz")
        core = [tuple(t) for t, v in library["learned"] if v >= 11]
        selected = core
        if m == "K1":
            selected = core[:1]
        if m == "Freq":
            selected = [tuple(t) for t, v in library["frequency"][:3]]
        if m == "Minus":
            oldlist = [tuple(t[1:3]) for t in read(path(k, "prior"))[-1]["terms"]]
            selected = [t for t in list(dict.fromkeys(oldlist))[:32] if t not in core]
        # random uses only the length and ignores the supplied pairs.
        directory = bytes(x for pair in selected for x in pair)
    raw += b"".join(
        map(
            section,
            [
                struct.pack("<I", len(train)),
                struct.pack("<I", 62002001 + k),
                table_raw(base),
                directory,
                b"",
                weights,
            ],
        )
    )
    return raw, dict(
        length=len(raw),
        input=sha(raw),
        teaching=n,
        examples=len(train),
        actions=sum((len(r.split()) - 4) // 2 for r in train),
        private=len(test),
        private_games=12 if old else 16,
        directory=len(directory),
        distinct=min(32, len(set(zip(directory[::2], directory[1::2])))),
        weights=len(weights),
    )


def cpu():
    s = resource.getrusage(resource.RUSAGE_CHILDREN)
    return s.ru_utime + s.ru_stime + time.process_time()


def fit(k, m):
    dest = path(k, m)
    cost = lab / (dest.stem + ".json")
    if dest.exists() and cost.exists():
        return
    mode = "source" if m in donors + ["tiny"] else "P" if m in ("Q", "T") else m
    if m in ("K", "K1", "Minus", "Freq"):
        mode = "P"
    if m == "R3":
        mode = "random"
    steps = 6 if m in donors else 1 if m == "tiny" else 10 if m in ("A", "P") else 2
    start = cpu()
    raw, c = payload(k, m)
    c["assembly"] = round(cpu() - start, 6)
    with tempfile.TemporaryDirectory(dir=lab) as d:
        root = Path(d)
        first, init = prepare(root, raw, mode)
        f = root / "state"
        c.update(init=init, start=f.stat().st_size, cycle=[])
        if k in (0, 18) and m == "P":
            demo = dst / f"entry-{k}.gz"
            if not demo.exists():
                freeze(demo, gzip.compress(f.read_bytes(), mtime=0))
        chain = [first]
        for i in range(steps):
            assert {p.name for p in root.iterdir()} == {"state", "learn"}
            text, spent = tool(root, "vi-step", "state", 1)
            current = parse(text)[0]
            prev = chain[-1]
            assert current["tick"] == i + 1 and len(current["trials"]) == 3
            assert current["n"] == (1056 if mode in ("source", "S") else 64)
            best = min(
                [(prev["loss"], -1)] + [(loss, j) for j, loss, *_ in current["trials"]]
            )[1]
            assert current["selected"] == (99 if best == -1 else best)
            if best == -1:
                assert current["digest"] == prev["digest"]
            else:
                assert current["pin"] == current["trials"][best][-1]
            c["cycle"].append([*spent, f.stat().st_size])
            chain.append(current)
        c["final_gz"] = len(gzip.compress(f.read_bytes(), compresslevel=1, mtime=0))
        put(dest, chain)
        put(cost, c)


def seal():
    names = {}
    costs = {}
    for k in range(36):
        for f in [path(k, m) for m in arms] + [
            dst / f"{name}-{k}.gz" for name in ["past", "later"]
        ]:
            names[f.name] = sha(f.read_bytes())
            costs[f.name] = read(lab / (f.stem + ".json"))
        first = {m: read(path(k, m))[0]["digest"] for m in targets}
        assert (
            len(set(first[m] for m in targets if m not in ("B", "C"))) == 1
            and first["B"] == first["C"]
        )
    names["library.json.gz"] = sha((dst / "library.json.gz").read_bytes())
    costs["library"] = read(lab / "library-cost.json")
    put(dst / "freeze.json", names)
    if not (dst / "costs.json.gz").exists():
        put(dst / "costs.json.gz", costs)
    print("Locked", len(names), sha((dst / "freeze.json").read_bytes()), flush=True)


if __name__ == "__main__":
    if "past" in sys.argv:
        partition(True)
    if "later" in sys.argv:
        partition(False)
    if "prior" in sys.argv or "fit" in sys.argv:
        for k in range(36):
            for m in donors if "prior" in sys.argv else ["tiny"] + targets:
                fit(k, m)
            print("trained", k, flush=True)
    if "freeze" in sys.argv:
        seal()
