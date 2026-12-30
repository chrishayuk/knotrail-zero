"""Export the fixed rank tie-breakers for offline, dependency-free replay."""

from evidence15 import read, put, out, families
import numpy as np

if __name__ == "__main__":
    offers = read(out / "offers.json")
    put(
        out / "ties.json",
        {
            f"{k}-{i}": np.random.default_rng(194000000 + j * 100 + i)
            .permutation(len(offers[k]) * 192)
            .reshape(-1, 192)
            .tolist()
            for j, k in enumerate(families)
            for i in (0, 1)
        },
    )
