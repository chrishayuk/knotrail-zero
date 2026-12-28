"""Reconstruct the retention tables and compare all full and cached revisions."""
from pathlib import Path
from statistics import mean, median
import sys

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "results/rehearsal"
arms = ["Recent", "Uniform", "Loss", "Index", "Learned", "Both"]


def read(name):
    return [line.split() for line in (root / (name + ".txt")).read_text().splitlines()
            if line and not line.startswith("#")]


def audit_revisions():
    warnings = [0] * 4
    for arm in arms + ["Cached"]:
        rows = []
        changes = []
        for seed in "123":
            run = read(f"{seed}-{arm}")
            assert [int(r[0]) for r in run] == list(range(1, 121))
            if arm == "Cached":
                for cached, full in zip(run, read(f"{seed}-Loss")):
                    assert cached[:12] == full[:12] and cached[17:] == full[17:]
                for step in range(20, 121, 20):
                    def frozen(name):
                        return (root / f"{seed}-{name}-{step}.policy").read_bytes()
                    assert frozen("Cached") == frozen("Loss")
            for i, r in enumerate(run):
                assert len(r) == 24 and r[1] in ("0", "1", "2")
                assert 0 <= int(r[10]) <= int(r[9]) <= min(128, int(r[8]))
                if i:
                    before = run[i-1]
                    assert r[5] == before[5 + int(before[1])]
                    assert (r[-1] == before[-1]) == (r[1] == "0")
                if arm != "Recent":
                    j = int(r[1])
                    assert float(r[5+j]) >= float(run[0][5]) - .01000001
                    for k in (2, 5):
                        assert float(r[k+j]) >= float(r[k]) - .00200001
            if arm == "Both":
                example = read(f"{seed}-example")
                assert len(example) == len({r[0] for r in example}) == 128
            changes.append(float(run[-1][5+int(run[-1][1])]) - float(run[0][5]))
            rows.extend(run)
        if arm != "Cached":
            for j in range(4):
                warnings[j] += sum(int(r[17+j]) for r in rows)
        times = [float(r[14]) for r in rows]
        lost, hits = (sum(int(r[i]) for r in rows) for i in (8, 9))
        restored = sum(r[1] == "2" and float(r[6]) < float(r[5]) <= float(r[7]) for r in rows)
        print(arm, "hold/proposal/repair", *(sum(r[1] == j for r in rows) for j in "012"),
              "restored", restored, "retrieved", hits, "/", lost, f"{hits/lost:.2%}",
              "selection us mean/median", round(mean(times)), round(median(times)),
              "historical change", f"{mean(changes):+.2%}")
    a, b, c, d = warnings
    print("Margin reversal with warning", b, "/", a, f"{b/a:.2%}",
          "without", d, "/", c, f"{d/c:.2%}")


def audit_scores():
    scores = read("scores")
    answers = read("answers")
    assert len(scores) == len({tuple(r[:3]) for r in scores}) == 111
    assert len(answers) == len({tuple(r[1:3]) for r in answers}) == 2542
    assert all(len(bits) == len(scores) and set(bits) <= set("01") for *_, bits in answers)
    baseline = {r[0]: i for i, r in enumerate(scores) if r[1] == "Start"}
    for j, row in enumerate(scores):
        wins, draws, losses = map(int, row[4:7])
        assert wins + draws + losses == 4802
        assert abs((wins + draws/2) / 4802 - float(row[3])) < 1e-7
        counts = [0] * 7
        gained = lost = 0
        for level, _, _, bits in answers:
            counts[int(level)] += int(bits[j])
            first = bits[baseline[row[0]]]
            gained += bits[j] > first
            lost += bits[j] < first
        assert counts + [gained, lost] == list(map(int, row[8:]))
    print("arm step points by seed / mean % / solved / double / force / gained / lost")
    for arm in ["Start"] + arms:
        for step in ([0] if arm == "Start" else range(20, 121, 20)):
            group = [r for r in scores if r[1:3] == [arm, str(step)]]
            assert {r[0] for r in group} == set("123")
            points = [(int(r[4]) + int(r[5])/2) / 4802 for r in group]
            print(arm, step, *(f"{p:.2%}" for p in points), f"{mean(points):.2%}",
                  *(round(mean(int(r[i]) for r in group), 2) for i in (8, 11, 14, 15, 16)))


if __name__ == "__main__":
    audit_revisions()
    audit_scores()
