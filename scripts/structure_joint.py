"""Diagnostic feasibility only. Discard all numerical witnesses. No player is trained."""

from structure_diagnose import lines, models
from structure_pairs import cap, root, possible
import csv


def study():
    labels = dict(row.split() for row in lines("conflict-labels.txt"))

    def optimal(s):
        best = next(c for c in "WDL" if c in labels[s])
        return tuple(i for i, x in enumerate(labels[s]) if x == best)

    reality = [row.split() for row in lines("theory.txt")]
    bad = [(s, t) for _, s, t, v, *_ in reality if v == "0"]
    assert len(bad) == 2
    with (root / "joint.csv").open("w") as file:
        w = csv.writer(file, lineterminator="\n")
        w.writerow("model source n feasible_both_all real_1 real_2".split())
        for m in models():
            v = dict(zip(labels, cap["features"](labels, m), strict=True))
            width = len(m.read_text().splitlines()) - 1
            real = [
                int(possible(v, [s, t], [optimal(s), optimal(t)], width))
                for s, t in bad
            ]
            for seed in range(301001, 301004):
                if m.stem != "direct" and str(seed) not in m.stem:
                    continue
                entries = []
                for r in lines(f"pairs-{seed}.txt"):
                    s, a, _, t, b, _, _, close, *_ = r.split()
                    if close == "0":
                        entries.extend([(s, int(a), v[s]), (t, int(b), v[t])])
                ok = cap["feasible"](entries, width)
                assert ok is not None
                w.writerow([m.stem, seed, len(entries), int(ok), *real])


if __name__ == "__main__":
    study()
