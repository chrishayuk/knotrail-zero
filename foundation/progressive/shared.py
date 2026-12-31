from pathlib import Path
import sys

sys.path.insert(0, "foundation/depth")
from train_bands import *

P = Path("foundation/progressive")
R = P / "results"
X = Path("work/progressive")
assert disc and __debug__


def prefix(h, n=16):
    return read(P / "references.json")["fits"][h][str(n)]["rules"]


def frozen(h, n=16):
    return encode(prefix(h, n))


def excluded():
    seen = prior()
    for h in range(6):
        for tag in ["t", "o"]:
            for rows in read(out / f"{tag}{h}-roots.gz"):
                for p in rows:
                    seen.add(key(replay(p)))
    for name in ["exam", "replication"]:
        for rows in read(out / f"o-{name}.json").values():
            for p in rows:
                seen.add(key(replay(p)))
    for kind in ["challenge", "eight"]:
        for j in range(0, 256, 32):
            for row in read(out / f"t-{kind}-{j}.gz"):
                seen.add(key(replay(row["root"])))
    return seen


def material():
    import hashlib

    path = out / "o-freeze.gz"
    rows = []
    for h, p in enumerate(read(path)["players"]):
        record = {}
        for n in ("6", "16"):
            file = X / f"{h}-{n}.txt"
            write_native(file, p[n])
            assert file.read_bytes() == (work / f"o{h}-{n}.txt").read_bytes()
            record[n] = dict(
                rules=p[n], native_sha256=hashlib.sha256(file.read_bytes()).hexdigest()
            )
        assert p["16"][:3] == p["6"]
        rows.append(record)
    save(
        P / "references.json",
        dict(
            name="Foundation 2 Direct RC1",
            canonical=0,
            source="810e33ff",
            state="internal only",
            fits=rows,
            archive=hashlib.sha256(path.read_bytes()).hexdigest(),
        ),
    )


def roots():
    seen = excluded()
    data = []
    for h in range(6):
        rng = Random(961100 + h)
        bands = []
        for j in range(4):
            bands.append(
                [
                    sample(rng, 60 - (17 + 4 * j + i % 4), seen, True)
                    for i in range(1152)
                ]
            )
        rng = Random(961200 + h)
        data.append(
            dict(
                bands=bands, dev=[sample(rng, 8 + 8 * (i % 2), seen) for i in range(64)]
            )
        )
        print(h, len(seen), flush=True)
    save(R / "training.gz", data)


if __name__ == "__main__":
    material()
    if "--roots" in sys.argv:
        roots()
