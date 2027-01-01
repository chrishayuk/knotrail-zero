"""Read locked models, check compiled execution, then open independent panels."""

import sys
import numpy as np
from fit import read, lab, put, sha, root, dest, schedules
from promote import route, methods
from examine import samples, play, prove, batch
from data import key

sys.path.insert(0, str(root.parent))
from paired import excluded  # noqa: E402


def models(p, h):
    fits = {
        m: read(dest / f"{p}-{h}-{m}.gz")["hist"]
        for m in (methods if p == "r" else schedules)
    }
    items = {}
    reference = {}
    for m, hist in fits.items():
        old = hist[0]["terms"]
        end = hist[-1]["terms"]
        if p == "w":
            for flag in ("off", "on"):
                prefix = old if flag == "on" else [r[:5] + [0] for r in old]
                items[m + "." + flag] = prefix + end[len(old) :]
            tag = m + (".on" if m == "full" else ".off")
        else:
            tag = m
            items[m] = end
            if m not in ("ordinary", "flat"):
                assert all(row[5] == 0 for row in old)
                # Keep source graph intact. Intervene on newly promoted links only.
                items[m + "-"] = [
                    row[:3] + [-1, 0, row[-1]] if 1200 <= row[0] < 1300 else row
                    for row in end
                ]
                flat = fits["flat"]
                attached = [t[:] for t in flat[-1]["terms"]]
                for j in (1, 2, 3):
                    menu = {(a, b): g for a, b, g in route(h, m, j, flat[1])}
                    for row in attached:
                        if (row[0] - 1200) // 20 == j:
                            g = menu.get(tuple(row[1:3]), -1)
                            if g >= 0:
                                assert attached[g] == flat[1]["terms"][g]
                                row[3:5] = [g, attached[g][0]]
                items[m + "+"] = attached
        assert items[tag] == end
        reference[tag] = hist[-1]["digest"]
    return items, reference


def parity(p, h, items, refs):
    files = (
        [f"confirm/{s}-{h}.txt" for s in ("learn", "qualify")]
        if p == "w"
        else [f"payback/{36 + h}-{s}.txt" for s in ("teach", "check")]
    )
    rows = [
        r.split()[2:4]
        for name in files
        for r in (lab.parents[1] / "vi" / name).read_text().splitlines()
    ]
    lines, cost = batch(h, {m: items[m] for m in refs}, "scores", rows)
    assert len(lines) == len(rows)
    values = np.fromiter(
        (int(v) for line in lines for v in line.split()[1:]), dtype="<i4"
    ).reshape(-1, len(refs))
    for i, (m, digest) in enumerate(refs.items()):
        got = sha(values[:, i].tobytes())
        assert got == digest, (p, h, m, got, digest)
    return [len(rows), values.size, *cost]


def assess(p):
    n, seed = (36, 68000000) if p == "w" else (12, 68100000)
    locks = read(dest / f"{p}-lock.json")
    assert len(locks) == n * (4 if p == "w" else 10)
    for name, digest in locks.items():
        assert sha((dest / name).read_bytes()) == digest
    folder = dest / p
    folder.mkdir(exist_ok=True)
    seen = excluded()
    older = list((root.parent / "results").glob("o-*.gz"))
    if p == "r":
        older += list((dest / "w").glob("o-*.gz")) + [dest / "w/end.json.gz"]
    for f in older:
        for _, a, b in read(f):
            seen.add(key(a, b))
    put(folder / "end.json.gz", samples(True, 512, seed + 2001, seen))
    costs = []
    for h in range(n):
        roots = samples(False, 64, seed + 1001 + h, seen)
        put(folder / f"o-{h}.gz", roots)
        checkpoint = lab / f"eval-{p}-{h}.json"
        if not checkpoint.exists():
            items, refs = models(p, h)
            check = parity(p, h, items, refs)
            proof = prove(h, dict(entry=[], **items), folder)
            games = play(h, items, folder, roots, list(items), seed + 10001 + 128 * h)
            put(checkpoint, dict(parity=check, proof=proof, games=games))
        costs.append(read(checkpoint))
        print(p, h, costs[-1], flush=True)
    if not (folder / "usage.json").exists():
        put(folder / "usage.json", costs)


if __name__ == "__main__":
    for study in sys.argv[1:]:
        assert study in ("w", "r")
        assess(study)
