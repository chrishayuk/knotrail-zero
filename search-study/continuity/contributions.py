"""Is any part of the 6077 scorer supporting B8? Decompose all its terms."""

import json
import numpy as np
from common import use, table
from convert import apply, replay, observe
from portable import terms, parent, indices, holds, codes, marks


def main():
    example = json.loads((use / "results/swings.json").read_text())["better"]
    b, s = replay(8, [-1 if p == 64 else p for p in bytes.fromhex(example["prefix"])])
    b = {i: v * s for i, v in b.items()}
    b = apply(apply(b, 1, 48), -1, 49)
    marked = marks(b, 8)[-1]
    cells = np.ones(65, dtype=np.int8)
    cells[-1] = 0
    for p, s in b.items():
        cells[p] = 2 + int(s < 0) + 2 * ((marked >> p) & 1)
    rows = []
    summary = []
    for k in range(3):
        ms, z = observe(k, b, 1)
        assert ms.tolist() == [56, 57]
        idx, tests, w = parent(k, 8)
        first = (codes[cells[idx[ms]]] & tests).all(2) * w
        g, v, i, c, j, d = terms(k, False)
        view = cells[indices(8)[ms]]
        active = np.array([True, False, True, False, True])[g]
        second = (holds[view[:, :, i], c] & ((j < 0) | holds[view[:, :, j], d])).sum(
            1
        ) * (active * v / 8)
        all_terms = np.hstack([first, second])
        assert np.array_equal(np.cumsum(all_terms, axis=1)[:, -1], z[:, 0])
        margin = z[0, 0] - z[1, 0]
        diffs = all_terms[0] - all_terms[1]
        for n, delta in enumerate(diffs):
            if delta != 0:
                rows.append(
                    [
                        k,
                        "base" if n < len(w) else "consumer",
                        n if n < len(w) else n - len(w),
                        *all_terms[:, n],
                        delta,
                        margin - delta,
                    ]
                )
        # Minimum number of positive contributions whose removal strictly reverses this pair.
        count = np.flatnonzero(np.cumsum(np.sort(diffs)[::-1]) > margin)
        summary.append(
            [
                k,
                margin,
                (diffs > 0).sum(),
                (diffs < 0).sum(),
                diffs[diffs > 0].sum(),
                -diffs[diffs < 0].sum(),
                (diffs > margin).sum(),
                int(count[0] + 1) if len(count) else "impossible",
            ]
        )
    table("attribution.csv", "history source index A8 B8 margin without_term", rows)
    table(
        "attribution_summary.csv",
        "history margin favors_A8 favors_B8 positive negative single_reversals min_removals",
        summary,
    )


if __name__ == "__main__":
    main()
