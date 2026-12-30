"""Exploratory checks of the relaxed absence criterion after the c7 control."""

import runpy
from util import table
from seven import discover


def main():
    ref = runpy.run_path("scripts/discover.py")
    rows = []
    for w, h, k in [(7, 4, 7), (7, 4, 6), (7, 4, 5), (7, 4, 4), (8, 7, 7)]:
        game = (w, h, k, True)
        for seed in [675001, 675002, 675003]:
            samples = ref["generate"](game, seed, 2048, (None, None))
            for n in [128, 2048]:
                claims, threshold = discover(
                    w, h, [v for _, a, b in samples[:n] for v in (a, b)]
                )
                absent = {m for m, v in claims if v is not None}
                minimal = {
                    m for m in absent if not any(s != m and s & m == s for s in absent)
                }
                deployed = ref["expand"](w, h, minimal)
                truth = ref["winning"](w, h, k)

                def inspect(own, a, z):
                    got = any(
                        (m >> a) & 1 and ((own | 1 << a) & m) == m for m in deployed
                    )
                    counts[2 * int(z) + int(got)] += 1

                counts = [0] * 4
                ref["generate"](game, 675004, 512, (None, None), inspect)
                rows.append(
                    [
                        w,
                        h,
                        k,
                        seed,
                        n,
                        len(absent),
                        len(minimal),
                        len(truth - deployed),
                        len(deployed - truth),
                        *counts,
                    ]
                )
    table(
        "variants.csv",
        "width height k seed games absent minimal missing extra tn fp fn tp",
        rows,
    )


if __name__ == "__main__":
    main()
