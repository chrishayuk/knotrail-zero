"""Conditional release of an earlier decision. No inference search."""

from learn_adapter import load, write, train, candidate, digest, check_load, res, lab
from repair_exam import heldout, observe, sealed
from collect import fresh, mark
from world import moves, advance, outcome, key
from evidence import pair
from random import Random
from pathlib import Path
from functools import lru_cache
import subprocess


def view(features, current, age):
    slots = features[3:9], features[9:]
    return [age, current, features[1], *slots[current], *slots[1 - current]]


def populate(h, start, seen):
    rng = Random(947131 + h)
    rows = []
    while len(rows) < 768:
        age = rng.randint(1, 3)
        p, b = fresh(rng, seen, rng.choice([54, 56]) - age * 2)
        a, x = observe(b, p)
        current = candidate(start, x)
        root = p
        for j in range(2 * age):
            legal = moves("o", b)
            if not legal or legal == (64,):
                break
            m = observe(b, p)[0][current] if j % 2 == 0 else rng.choice(legal)
            b = advance("o", b, m)
            p += (m,)
        else:
            if len(moves("o", b)) < 2 or key("o", b) in seen:
                continue
            a, x = observe(b, p)
            seen.add(key("o", b))
            y = pair("o", b, p, rng)
            if current:
                y = [y[i ^ 1] for i in range(12)]
            rows.append(
                dict(
                    id=bytes(p).hex(),
                    features=view(x, current, age),
                    actions=[current, 1 - current],
                    outcomes=y,
                )
            )
            assert len(p) - len(root) == 2 * age
    return rows


def acquire():
    old = sealed()
    fits = {}
    lessons = {}
    # Rebuild exclusion set from actually used rows for identical resume behaviour.
    seen = heldout()
    for j in range(3):
        for p in load(Path(f"work/repair2/panel{j}.gz"))["paths"]:
            mark(seen, p, True)
    for h in range(6):
        check_load()
        start = old[f"{h}-relative"]
        path = lab / f"teach-o{h}.gz"
        if not path.exists():
            write(path, populate(h, start, seen.copy()))
        rows = load(path)
        for r in rows:
            mark(seen, bytes.fromhex(r["id"]), True)
        lessons[str(h)] = rows
        fits[str(h)] = dict(train("o", h, "release", rows), start=start)
    write(res / "o-lessons.gz", lessons)
    write(res / "o-fits.gz", fits)
    write(res / "o-seal.json", {k: digest(f) for k, f in fits.items()})
    return seen


def panel(j, seen, intervene=False):
    fits = load(res / "o-fits.gz")
    assert len(fits) == 6 and load(res / "o-seal.json") == {
        k: digest(v) for k, v in fits.items()
    }
    rng = Random(944122 + j)
    roots = [fresh(rng, seen, 54) for _ in range(512)]
    paths = [p for p, b in roots]
    traces = {}
    if intervene:
        archived = load(res / f"o{j}.gz")
        assert [list(p) for p in paths] == archived["paths"]
        traces.update(archived["traces"])

    @lru_cache(None)
    def read(b, p):
        if bytes(p).hex() in traces:
            return traces[bytes(p).hex()]
        a, x = observe(b, p)
        traces[bytes(p).hex()] = (a, x)
        return a, x

    def visit(b, p, side, current, age):
        legal = moves("o", b)
        if not legal:
            return outcome("o", b) == side
        if side < 0:
            return all(
                visit(advance("o", b, m), p + (m,), 1, current, age) for m in legal
            )
        a, x = read(b, p)
        if x is not None:
            before = current
            if mode == "A":
                current = 0
            elif mode == "B":
                current = 1
            elif current is None or mode == "renew":
                current = candidate(fit["start"], x)
            elif mode in ("learn", "visible", "restart"):
                if mode == "restart":
                    current = candidate(fit["start"], x)
                if (mode != "visible" or a[0] != a[1]) and candidate(
                    fit["model"], view(x, current, age)
                ):
                    current = 1 - current
            if before is not None:
                counts[0] += 1
                if before != current:
                    counts[1] += 1
                    counts[2] += int(a[0] != a[1])
                    age = 0
            age += 1
        m = a[current or 0]
        stream.append(m)
        return visit(advance("o", b, m), p + (m,), -1, current, age)

    proofs = {}
    for h, fit in fits.items():
        check_load()
        roles = (["A", "B"] if h == "0" else []) + ["hold", "renew", "learn"]
        for mode in ["learn", "visible", "restart"] if intervene else roles:
            seq = []
            for p, b in roots:
                stream = []
                counts = [0, 0, 0]
                verdict = visit(b, p, 1, None, 0)
                seq.append((int(verdict), bytes(stream).hex(), counts))
            lines = "".join(
                bytes(p).hex() + " " + r[1] + "\n"
                for p, r in zip(paths, seq, strict=True)
            )
            assert list(
                map(
                    int,
                    subprocess.check_output(
                        ["work/f2/verify-o"], input=lines, text=True
                    ).split(),
                )
            ) == [r[0] for r in seq]
            proofs[mode + h] = seq
            print(j, mode, h, sum(r[0] for r in seq))
    if intervene:
        for h in fits:
            assert digest(proofs["learn" + h]) == digest(
                archived["proofs"]["learn" + h]
            )
            del proofs["learn" + h]
        new = {k: v for k, v in traces.items() if k not in archived["traces"]}
        write(res / f"ablate{j}.gz", dict(proofs=proofs, traces=new))
    else:
        write(res / f"o{j}.gz", dict(paths=paths, proofs=proofs, traces=traces))


if __name__ == "__main__":
    import sys

    seen = acquire()
    for j in range(2):
        panel(j, seen, "--intervene" in sys.argv)
