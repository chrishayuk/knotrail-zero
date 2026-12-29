"""Freeze students using self-play alone, then generate the independent match sample."""

from pathlib import Path
import random
import runpy
from hashlib import sha256

root = Path("results/zero-iii")
lab = Path("work/zero-iii")


def record(p, data):
    if p.exists():
        assert p.read_bytes() == data, p
    else:
        p.write_bytes(data)


def freeze():
    choices = []
    dev = []
    for seed in range(301001, 301004):
        data = (lab / f"dev-{seed}.txt").read_bytes()
        lines = data.decode().splitlines()
        assert len(lines) == 15 and len(set(r.split()[1] for r in lines)) == 15
        dev.extend(lines)
        scores = []
        for row in lines:
            i, name, size, right, n, teacher, choicestring = row.split()
            assert int(i) == seed and len(teacher) == len(choicestring) == int(n)
            assert int(right) == sum(a == b for a, b in zip(teacher, choicestring))
            if name != "parent":
                scores.append((-int(right), int(size), name))
        _, _, winner = min(scores)
        model = f"{winner}-{seed}.model"
        raw = (lab / model).read_bytes()
        record(root / model, raw)
        choices.append(f"{sha256(raw).hexdigest()}  {model}\n")
        print(seed, sorted(scores)[:3])
    record(root / "dev.txt", ("\n".join(dev) + "\n").encode())
    record(root / "students.sha256", "".join(choices).encode())


def panel():
    # No decisions or outcomes. Only compare board identities for exclusions.
    reserve = runpy.run_path("scripts/crossover-reserve.py")
    key = reserve["key"]
    used = reserve["used"].copy()
    used.update(
        key(s) for s in Path("results/clock-cup/openings.txt").read_text().splitlines()
    )
    for seed in range(301001, 301004):
        rows = (lab / f"path-{seed}.txt").read_text().splitlines()
        used.update(key(r.split()[1][:6]) for r in rows)
    print("Excluded six-ply identities", sum(sum(map(len, k)) == 6 for k in used))
    rng = random.Random(301008)
    starts = []
    for _ in range(200000):
        s = "".join(str(rng.randrange(7)) for _ in range(6))
        k = key(s)
        if k in used:
            continue
        used.add(k)
        starts.append(s)
        if len(starts) == 512:
            break
    assert len(starts) == 512
    data = ("\n".join(starts) + "\n").encode()
    print("Starts", len(starts), sha256(data).hexdigest())
    record(root / "openings.txt", data)


if __name__ == "__main__":
    freeze()
    panel()
