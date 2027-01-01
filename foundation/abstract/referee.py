from archive import *
from collections import Counter
import subprocess, tempfile


def arguments():
    for tag, roots in [("scope", old("roots")), ("actions", read("roots"))]:
        for h in range(6):
            for i, (a, v, hits) in enumerate(read(tag + str(h))):
                if not hits:
                    continue
                arms = {}
                for arm, rows in enumerate(hits):
                    for r in rows:
                        arms.setdefault(tuple(r), set()).add(arm)
                for r, arms_used in arms.items():
                    yield tag, h, i, roots[i], r, arms_used == {3}


def certify():
    items = {}
    for tag, h, i, p, r, weak in arguments():
        key = (p, *r[1:-1])
        items[key] = items.get(key, True) and weak
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "referee"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", here / "grid.cpp", "-o", exe], check=True
        )
        lines = subprocess.check_output(
            [exe], input="".join(" ".join(map(str, k)) + "\n" for k in items), text=True
        ).splitlines()
    c = Counter()
    bad = []
    for (k, weak), line in zip(items.items(), lines, strict=True):
        leaves, w = line.split()
        if not weak:
            assert int(leaves) > 0, (k, w)
            c["claims"] += 1
            c["leaves"] += int(leaves)
        else:
            c["relaxed"] += 1
            if w != "-":
                c["refuted"] += 1
                if len(bad) < 16:
                    bad.append([list(k), w])
    print(c, bad[:1])
    return [dict(c), bad]


if __name__ == "__main__":
    record("certified", certify())
