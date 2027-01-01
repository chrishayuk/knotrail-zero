"""Acquire set-valued relations offline from an earlier slice of the sealed paths."""

import gzip
import random
import tempfile
import shutil
from pathlib import Path
import json
import numpy as np
from common_acq import lab, out, save, sha, store
from native import invoke

access = ["static", "once", "chain"]


def raw(boards):
    return np.array(boards, dtype="<u8").T.tobytes()


def observation(path, t):
    # The prefix specifies a real trajectory. Reconstruct the observations,
    # withholding all rules of the game from the graph.
    owner = {28: 1, 35: 1, 27: -1, 36: -1}
    placed = 0
    changes = set()
    for turn, m in enumerate(path):
        if m == 64:
            continue
        side = (-1) ** turn
        assert m not in owner
        flipped = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == dy == 0:
                    continue
                x, y = m % 8 + dx, m // 8 + dy
                stack = []
                while 0 <= x < 8 and 0 <= y < 8:
                    u = 8 * y + x
                    if owner.get(u) != -side:
                        if owner.get(u) == side:
                            flipped.extend(stack)
                        break
                    stack.append(u)
                    x += dx
                    y += dy
        assert flipped
        owner.update(dict.fromkeys([*flipped, m], side))
        placed += 1
        if placed == t:
            earlier = dict(owner)
        elif placed > t:
            changes.update(flipped)
    assert placed == 54
    return (
        *[sum(1 << m for m, v in earlier.items() if v == s) for s in (1, -1)],
        sum(1 << m for m in changes if m in earlier),
    )


def evidence(k):
    path = out / f"lessons-{k}.gz"
    assert sha(path) == json.loads((out / "seal.json").read_text())[path.name]
    rng = random.Random(758113 + k)
    boards = [
        observation(bytes.fromhex(row.split()[0]), rng.randint(28, 44))
        for i, row in enumerate(gzip.open(path, "rt"))
        if i % 3 != 2
    ]
    assert len(boards) == 4096
    return raw(boards)


def rules(text):
    accepted = []
    candidates = {}
    for line in text.splitlines():
        kind, idx, *args = line.split()
        if kind == "trial":
            j, src, a, b, train, bad, private, fail = map(int, args)
            candidates[j] = (src, a, b, train, bad, private, fail)
        else:
            assert int(idx) == 300 + len(accepted)
            supports = [v[5] if v[4] == v[6] == 0 else 0 for v in candidates.values()]
            if kind == "stop":
                assert max(supports, default=0) == 0
                break
            assert (
                kind == "accept"
                and max(supports) > 0
                and int(args[0]) == supports.index(max(supports))
            )
            accepted.append(candidates[int(args[0])])
            candidates = {}
    return accepted


def fit(k, a, obs, prefix="persist"):
    name = f"{prefix}-{k}-{access[a]}"
    if (out / (name + ".txt")).exists():
        return
    with tempfile.TemporaryDirectory(dir=lab) as place:
        d = Path(place)
        data = d / "inputs"
        data.write_bytes(obs)
        path = d / "graph.sqlite"
        invoke("facts-init", path, data, a)
        data.unlink()
        copy = d / "copy.sqlite"
        shutil.copyfile(path, copy)
        log = invoke("facts-step", path, 8)
        learned = rules(log)
        if a == 2:
            first = invoke("facts-step", copy, 1)
            resumed = d / "resume.sqlite"
            shutil.copyfile(copy, resumed)
            assert first + invoke("facts-step", resumed, 7) == log
        save(
            name + ".sqlite.gz",
            gzip.compress(path.read_bytes(), compresslevel=3, mtime=0),
        )
        save(name + ".txt", log)
        print(name, len(learned), learned, flush=True)


if __name__ == "__main__":
    for k in range(3):
        obs = evidence(k)
        for a in (2, 0, 1):
            fit(k, a, obs)
    store("persistence.json", {p.name: sha(p) for p in out.glob("persist-*")})
