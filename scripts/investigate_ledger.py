"""Check the stored agenda and retain the changes to earlier comparisons."""

from investigate import Bank, root, lab, relations, bounds, bits, static, arms
import csv
import numpy as np


def main():
    with (root / "history.csv").open("w") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(
            "history stage row prefix a b old new trials_a_before trials_b_before trials_a_after trials_b_after".split()
        )
        for seed in range(301001, 301004):
            b = Bank(seed)
            with (root / f"schedule-{seed}.csv").open() as f:
                check = {
                    int(r["stage"]): r for r in csv.DictReader(f) if r["arm"] == "carry"
                }
            start = 0
            old = previous = None
            for stage in range(1, 5):
                n = int((b.stage < stage).sum())
                x = b.value[:n]
                legal = b.legal[:n]
                for arm in arms:
                    codes = np.fromfile(lab / f"{arm}-{seed}-{stage}.bin", dtype="<u8")
                    actual = (codes[:, None, None] & bits) != 0
                    if arm in ["random", "info", "carry"]:
                        counts = np.fromfile(
                            lab / f"{arm}-{seed}-{stage}.u8", dtype=np.int8
                        ).reshape(n, 7)
                        assert np.isin(counts, [2, 4, 6]).all()
                        assert int((counts * b.funded[:n]).sum()) == 4 * int(
                            b.funded[:n].sum()
                        )
                        r = relations(*bounds(x, counts), legal)
                        # Mutating every unrevealed trial cannot change the target.
                        altered = x.copy()
                        altered[:, :, :6][np.arange(6) >= counts[:, :, None]] = 9999
                        assert np.array_equal(
                            r, relations(*bounds(altered, counts), legal)
                        )
                    else:
                        r = static(x, legal, arm)
                    assert np.array_equal(actual, r)
                    if arm != "carry":
                        continue
                    order = r.astype(int) - r.swapaxes(1, 2)
                    if start:
                        assert old is not None and previous is not None
                        assert (counts[:start] >= previous).all()
                        changed = np.triu(order[:start] != old, k=1)
                        rec = check[stage]
                        for field, mask in [
                            ("old_resolved", old == 0),
                            ("old_reopened", order[:start] == 0),
                            ("old_reversed", old * order[:start] == -1),
                        ]:
                            assert int(rec[field]) == (changed & mask).sum()
                        for k, a, c in zip(*np.where(changed)):
                            assert (
                                counts[k, a] > previous[k, a]
                                or counts[k, c] > previous[k, c]
                            )
                            out.writerow(
                                [
                                    seed,
                                    stage,
                                    k,
                                    b.s[k],
                                    a,
                                    c,
                                    old[k, a, c],
                                    order[k, a, c],
                                    previous[k, a],
                                    previous[k, c],
                                    counts[k, a],
                                    counts[k, c],
                                ]
                            )
                    old, previous = order, counts
                start = n


if __name__ == "__main__":
    main()
