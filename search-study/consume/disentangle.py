"""Separate what the miner knew from what the prediction operator can read."""

from shared_v import table, store, work, res
from train import call, section
from external import position
from catalog import check
import json
import tempfile
import gzip
from pathlib import Path
import numpy as np


def pop(z):
    return (
        int(np.unpackbits(z.view("u1").ravel()).sum())
        if z.flags.c_contiguous
        else pop(z.copy())
    )


def run():
    check()
    results = []
    emitted = {}
    with tempfile.TemporaryDirectory(dir=work) as root:
        src = Path(root) / "test"
        dst = Path(root) / "result"
        for family in ("random", "shift"):
            xy = []
            for i in range(16):
                xy.extend(
                    position(r.split()[0])
                    for r in gzip.open(res / f"single-{family}-{i}.gz", "rt")
                )
            a, b = np.array(xy, "<u8").T
            true = np.array(
                [
                    int(line.split()[0])
                    for line in gzip.open(res / f"ext-{family}.gz", "rt")
                ],
                "<u8",
            )
            src.write_bytes(section(a.tobytes()) + section(b.tobytes()))
            labels = ["plain", "site", "link", "chain"]
            cache = {}
            for k in range(3):
                for language in labels:
                    for n in (128, 512, 1536):
                        key = f"{k}-{language}-{n}"
                        text = call(
                            "use-cross",
                            work / f"survey-{k}.sqlite",
                            f"survey/{language}/{n}",
                            src,
                            dst,
                        )
                        library = json.loads(text)
                        if key in emitted:
                            assert library == emitted[key]
                        emitted[key] = library
                        masks = np.fromfile(dst, "<u8").reshape(len(a), 4, 4)
                        if text in cache:
                            assert np.array_equal(masks, cache[text])
                        cache[text] = masks
                        for j, seed in enumerate(labels):
                            known = masks[:, j, 0]
                            for index, method in enumerate(
                                ("inherited", "raw-once", "once", "closure")
                            ):
                                v = masks[:, j, index]
                                assert np.all((v & known) == known)
                                results.append(
                                    [
                                        family,
                                        k,
                                        language,
                                        n,
                                        seed,
                                        method,
                                        len(a),
                                        pop(true),
                                        pop(v & true),
                                        pop(v & ~true),
                                        int(((v & ~true) != 0).sum()),
                                        pop((v & true) & ~known),
                                    ]
                                )
                print("crossed", family, k, len(cache), flush=True)
    table(
        "crossed.csv",
        "family k learned games seed apply boards available correct refuted wrong_boards added",
        results,
    )
    store("catalogs.json", json.dumps(emitted, sort_keys=True) + "\n")


if __name__ == "__main__":
    run()
