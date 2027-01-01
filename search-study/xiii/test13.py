"""Generate both panels from pre-specified streams with no fit changes."""

import subprocess
from learn13 import (
    names,
    out,
    previous,
    work,
    read,
    put,
    receipt,
    sha,
    call,
    cpu,
    offer,
    write_panel,
    restrict,
    pairs,
    panel,
)
from xii import exclude
from xi_fresh import prior
from audit12 import canonical


def check_lock():
    r = read(out / "lock.json")
    assert names == r["names"]
    for f, s in r["files"].items():
        assert sha((out / f).read_bytes()) == s


def sample(g):
    t = cpu()
    seen = prior() if g == "o" else set()
    seen.update(canonical(g, a, b) for a, b in exclude(g))
    for i in range(3):
        seen.update(map(tuple, read(previous / f"{g}-train{i}.gz")["visited"]))
    for d, sets in [
        (previous, ["roots", "games", "challenge"]),
        (previous / "replication", ["roots", "games"]),
    ]:
        for name in sets:
            seen.update(canonical(g, *r[:2]) for r in read(d / f"{g}-{name}.gz"))
    path = work / "blocked"
    with path.open("w") as stream:
        for a, b in seen:
            stream.write(f"{a} {b}\n")
    for i in range(2):
        data = {}
        for j, (kind, n) in enumerate(
            [("roots", 4096), ("games", 1024), ("challenge", 512)]
        ):
            seed = 170000000 + 100 * ord(g) + i * 10 + j
            raw = subprocess.check_output(
                [
                    work / g / "run",
                    kind,
                    panel(g),
                    str(seed),
                    str(n),
                    path,
                    work / "visited",
                ],
                text=True,
            )
            rows = []
            for line in raw.splitlines():
                a, b, history, *_ = line.split()
                row = [int(a), int(b), history]
                k = canonical(g, *row[:2])
                assert k not in seen
                seen.add(k)
                rows.append(row)
            assert len(rows) == n
            with path.open("a") as stream:
                stream.write(pairs(rows))
            data[kind] = rows
        put(out / f"{g}-{i}-input.gz", data)
    receipt("generate-" + g, cpu() - t)


def test(g, i):
    t = cpu()
    data = read(out / f"{g}-{i}-input.gz")
    f = out / f"{g}-models.txt"
    result = {}
    for kind, rows in data.items():
        if kind == "games":
            games = call(g, "play", f, rows)
            assert all(
                z[0] == 2 and len(z) == len(names) and 0 <= min(z) and max(z) <= 4
                for z in games
            )
            result["games"] = games
            continue
        trace = call(g, "inspect", f, rows)
        raw = call(g, "proof", f, rows)
        for proof, (features, mm, values, *scores) in zip(raw, trace, strict=True):
            assert len(proof) == len(names) + 1 and mm == [r[0] for r in proof[1:]]
            assert all(v <= proof[0] and (not win or v == 1) for _, v, win in proof[1:])
            assert (len(features) == 38) == (mm[0] != mm[1])
            if kind == "challenge":
                assert mm[0] != mm[1]
        result[kind] = dict(trace=trace, proof=raw)
    put(out / f"{g}-{i}-out.gz", result)
    receipt(f"eval-{g}{i}", cpu() - t)


def series(h):
    t = cpu()
    start = offer(h, 0)[0]
    slots = [offer(h, j)[1] for j in range(10)]
    m = {"entry": start, "step1": restrict(start, slots[0], 1), "group": []}
    for j in range(1, 10):
        m[f"step{j+1}"] = restrict(start, slots[j], 1)
    p = work / "series"
    write_panel(h + 1, m, p)
    cfg = work / "seq.txt"
    cfg.write_text((out / "o-models.txt").read_text() + "mean 1 -1 0\n" * 13)
    result = []
    for i in range(2):
        data = read(out / f"o-{i}-input.gz")
        games = call("o", "play", cfg, data["games"], p)
        roots = call("o", "proof", cfg, data["roots"], p)
        assert all(len(z) == 31 and z[0] == 2 for z in games)
        assert all(
            len(z) == 32
            and all(v <= z[0] and (not win or v == 1) for _, v, win in z[1:])
            for z in roots
        )
        result.append(dict(games=games, roots=roots))
    put(out / f"series-{h}.gz", dict(slots=[q[0] for q in slots], tests=result))
    receipt(f"series-{h}", cpu() - t)


def main():
    check_lock()
    for g in "oc":
        if not (out / f"{g}-1-input.gz").exists():
            sample(g)
        for i in range(2):
            if not (out / f"{g}-{i}-out.gz").exists():
                test(g, i)
    for h in range(3):
        if not (out / f"series-{h}.gz").exists():
            series(h)


if __name__ == "__main__":
    main()
