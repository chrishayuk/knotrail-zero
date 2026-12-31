"""New legal trajectories. No proof, solver verdict or test outcome as evidence."""

from common import out, load, write, archive
from world import new, advance, key, sample, context
from evidence import initial, direct, pair, Random
from qualification import earlier_othello
from zipfile import ZipFile
import json
import gzip


def mark(seen, path, fresh=False):
    b = new("o")
    for a in path:
        b = advance("o", b, a)
    k = key("o", b)
    if fresh:
        assert k not in seen
    seen.add(k)


def exclusion():
    cache = out / "excluded.gz"
    if not cache.exists():
        seen, _ = initial("o")
        # Only identities are used from the older populations.
        for row in earlier_othello():
            mark(seen, bytes.fromhex(row["root"]))
        with ZipFile(archive / "lessons.zip") as src:
            for n in src.namelist():
                if n.startswith("o"):
                    for r in json.loads(gzip.decompress(src.read(n))):
                        mark(seen, bytes.fromhex(r["id"]))
        for j in range(2):
            for p in load(archive / f"o{j}.gz")["roots"]["ends"]:
                mark(seen, p)
        write(cache, sorted(seen))
    return set(load(cache))


def fresh(rng, seen, ply):
    p, b = sample("o", rng, seen, set(), ply)
    seen.add(key("o", b))
    return p, b


def rows(h):
    return [r for k in range(12) for r in load(out / f"teach-{h}-{k}.gz")]


if __name__ == "__main__":
    seen = exclusion()
    print("Excluded", len(seen))
    for h in range(6):
        for k in range(12):
            file = out / f"teach-{h}-{k}.gz"
            if file.exists():
                old = load(file)
                assert len(old) == 64
                for r in old:
                    mark(seen, bytes.fromhex(r["id"]), True)
                continue
            batch = []
            rng = Random(9625100 + 100 * h + k)
            for n in range(64):
                p, b = fresh(rng, seen, [54, 54, 56, 58][n % 4])
                a = [direct("o", b, p, m) for m in (0, 1)]
                batch.append(
                    dict(
                        id=bytes(p).hex(),
                        moves=a,
                        features=context("o", b, p, a),
                        outcomes=pair("o", b, p, rng),
                    )
                )
            write(file, batch)
            print(h, k, len(seen))
