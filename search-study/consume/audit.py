"""Offline integrity and accounting audit with only the Python standard library."""

from pathlib import Path
import csv
import gzip
import hashlib
import json
import statistics
import sys
import math

here = Path(__file__).resolve().parent
res = here / "results"
sys.path.insert(0, str(here.parent / "iii"))
from reversi_audit import check  # noqa: E402


def load(name):
    return json.loads((res / name).read_bytes())


def read(name):
    with (res / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def check_trace(path):
    # Reconstruct each acceptance using only the three offered costs and parent cost.
    records = [
        s.split()
        for s in path.read_text().splitlines()
        if s.split()[0] in {"parent", "candidate", "commit"}
    ]
    assert len(records) % 5 == 0 and records
    holds = 0
    for j in range(0, len(records), 5):
        head, *private, published = records[j : j + 5]
        assert head[0] == "parent" and published[0] == "commit"
        assert all(s[1:3] == head[1:3] for s in private + [published])
        assert [p[0] for p in private] == ["candidate"] * 3
        assert [p[3] for p in private] == list("012")
        best = min(private, key=lambda p: int(p[4]))
        if int(best[4]) < int(head[4]):
            assert published[3:] == best[3:]
        else:
            assert published[3:5] == ["99", head[4]]
            holds += 1
        assert all(len(bytes.fromhex(s[5])) == 32 for s in private + [published])
    return len(records) // 5, holds


def structure():
    for path in [res / "frozen.json", *sorted(res.glob("*-lock.json"))]:
        for fn, pin in load(path.name).items():
            assert hashlib.sha256((res / fn).read_bytes()).hexdigest() == pin
    traces = [res / "c4-learning.txt", res / "fold.txt"]
    for glob in (
        "learning-?.txt",
        "strong-?.txt",
        "wide-?.txt",
        "plateau-?.txt",
        "induced-?.txt",
        "survey-?-*.txt",
        "course-?.txt",
        "depth-?.txt",
        "resumed-?.txt",
    ):
        traces.extend(sorted(res.glob(glob)))
    results = [check_trace(path) for path in traces]
    print(
        "Trace files, proposal groups (incl. replay), holds",
        len(results),
        *map(sum, zip(*results)),
    )
    pins = load("edit.json")["pins"]
    assert [
        int(pins[k])
        for k in ("boards", "errors_removed", "correct_lost", "undo_disagreements")
    ] == [1024, 10, 6, 0]
    for k in range(3):
        records = (res / f"survey-{k}.txt").read_text().splitlines()
        selected = {
            s.split()[1]: int(s.split()[2]) for s in records if s.startswith("adopt ")
        }
        assert [
            selected["learned-" + n] for n in ("plain", "site", "link", "chain")
        ] == [0, 0, 512, 512]
        x = load(f"resumed-{k}.json")
        assert x["start"] == load(f"survey-{k}-chain.json")
        y = load(f"course-{k}.json")
        assert y["full192"] == x["later"] and y["offline"] == x["offline"]
        assert x["later"] == load(f"depth-{k}.json")["acquired"]
        for model in x.values():
            seen = {0}
            for node, _, _, _, parent, _ in model:
                assert parent in seen and node not in seen
                seen.add(node)
    for method, correct in (("graph", 314801), ("witness0", 533835)):
        tests = [
            r
            for r in read("coverage")
            if r["panel"].startswith("stress") and r["method"] == method
        ]
        assert [
            sum(int(r[k]) for r in tests)
            for k in ("boards", "permanent", "correct", "refuted")
        ] == [17408, 687057, correct, 0]
    assert sum(int(r["scores"]) for r in read("parity")) == 97664
    assert sum(int(r["final_scores"]) for r in read("restart")) == 396969
    for row in read("new-coverage"):
        if row["program"] in ("chain", "link"):
            assert all(
                int(row[k]) == 0
                for k in ("false", "positives_vs_earlier", "omissions_vs_earlier")
            )
    for r in read("course-end"):
        assert (
            int(r["before"]) - int(r["lost"])
            == int(r["retained"])
            == int(r["wins"]) - int(r["gained"])
        )
    print(
        "Frozen inputs, acquired directions, edits, dependency and continuation checks passed"
    )


def check_panel(name, arms, streams, ref, primary, starts):
    paths = (res / starts).read_text().splitlines()
    assert len(paths) == len(set(paths)) == 2048
    totals = [[0] * len(arms) for p in paths]
    for k in range(streams):
        for j in range(32):
            with gzip.open(res / f"{name}-{k}-{j}.gz", "rt") as f:
                for t, row in zip(range(128), f, strict=True):
                    i = 64 * j + t // 2
                    games = row.split()
                    assert len(games) == len(arms)
                    if name == "stages":
                        assert games[0] == games[1]
                    ends = {
                        path: check(paths[i] + path, t % 2, None) for path in set(games)
                    }
                    for g, path in enumerate(games):
                        totals[i][g] += ends[path]
    scores = read(name)
    for j, arm in enumerate(arms):
        v = [(row[j] - row[arms.index(ref)]) / (4 * streams) for row in totals]
        u = [row[j] / (4 * streams) for row in totals]
        avg = statistics.mean(v)
        spread = 1.96 * statistics.stdev(v) / math.sqrt(len(v))
        [r] = [
            r
            for r in scores
            if r["family"] == "all" and r["arm"] == arm and r["ref"] == ref
        ]
        for key, val in zip(
            ("score", "delta", "lower", "upper"),
            (statistics.mean(u), avg, avg - spread, avg + spread),
            strict=True,
        ):
            assert abs(float(r[key]) - val) <= 5.00001e-7, (key, val, r)
        if arm == primary:
            print(
                name,
                len(paths) * 2 * streams * len(arms),
                "verified games",
                arm,
                "minus",
                ref,
                *(round(100 * t, 3) for t in (avg, avg - spread, avg + spread)),
                flush=True,
            )


def verify_extensions():
    assert all(
        v["counterexample"] == "unsat" for v in load("certificate.json")["result"]
    )
    for row in read("discovery"):
        assert 0 < int(row["first_hold"]) <= 24
        k = row["fit"]
        stem = "plateau" if row["group"] == "0" else "induced"
        obj = load(f"{stem}-{k}.json")
        stalled = obj["stalled"]
        assert len(stalled) == int(row["base"])
        for arm in ["library", "atomic"]:
            fitted = obj[arm]
            assert fitted[: len(stalled)] == stalled
            for i, term in enumerate(fitted):
                if term[3] >= 0:
                    assert 0 <= term[3] < i and fitted[term[3]][0] == term[4]
        assert int(row["new_gate"]) == sum(
            t[4] > 0 and t[3] >= len(stalled) for t in obj["library"]
        )
    proof = read("graph-cubes")
    assert len(proof) == 5
    for p in proof:
        mix = sum(
            (1 if i.bit_count() % 2 == 0 else -1) * int(p[f"p{i}"]) for i in range(8)
        )
        assert mix == int(p["mixed"]) != 0
        k = int(p["fit"])
        name = f"plateau-{k}.txt" if k < 3 else f"induced-{k % 3}.txt"
        assert p["pin"] in (res / name).read_text()
    figures = read("compile-check")
    assert sum(int(r["scores"]) for r in figures) == 489243
    assert sum(int(r["boards"]) for r in figures) == 103040
    assert all(
        int(r["depth"]) == int(r["single_links"]) + 1 for r in read("depth-examples")
    )
    for row in read("nested"):
        assert (
            int(row["net"])
            == int(row["gained"]) - int(row["lost"])
            == sum(map(int, row["differences_by_fit"].split()))
        )
    for sample in ("replica-games", "replica-proof"):
        rows = read(sample)
        assert len(rows) == 50
        for r in rows:
            assert (
                abs(
                    float(r["delta"])
                    - statistics.mean(float(r[f"h{k}"]) for k in range(3))
                )
                <= 5.01e-7
            )
    print(
        "Discovery dependencies, graph certificates, transfers and independent cohorts passed"
    )


def final_transcripts():
    """Recover each stored score from its complete path, with no match engine."""
    paths = (res / "final-starts.txt").read_text().splitlines()
    assert len(paths) == 8192
    for j in range(128):
        for k in range(3):
            scores = (res / f"points-{j}-{k}.bin").read_bytes()
            assert len(scores) == 1024
            with gzip.open(res / f"final-{j}-{k}.gz", "rt") as archive:
                for t, line in zip(range(128), archive, strict=True):
                    prefix = paths[j * 64 + t // 2]
                    moves = line.split()
                    assert len(moves) == 8
                    results = {p: check(prefix + p, t % 2, None) for p in set(moves)}
                    assert bytes(results[p] for p in moves) == scores[8 * t : 8 * t + 8]
    print("393216 final game paths agree with stored outcomes")


def final_scores():
    # A second implementation of pairing, using the compact outcomes written
    # by the independent transcript replay, without using NumPy reshaping.
    tables = read("final")
    assert len(tables) == 144
    arms = ["stalled", "atomic", "library", "muted"]
    paths = (res / "final-starts.txt").read_text().splitlines()
    assert len(paths) == len(set(paths)) == 8192
    values = []
    for j in range(128):
        blocks = [(res / f"points-{j}-{k}.bin").read_bytes() for k in range(3)]
        assert all(len(x) == 128 * 8 and max(x) <= 2 for x in blocks)
        for i in range(64):
            values.append(
                [
                    [
                        [
                            (block[16 * i + 4 * h + m] + block[16 * i + 4 * h + 8 + m])
                            / 4
                            for m in range(4)
                        ]
                        for block in blocks
                    ]
                    for h in range(2)
                ]
            )
    for name, ids in [("combined", [0, 1]), ("first", [0]), ("new", [1])]:
        per_start = [
            [
                sum(v[h][k][m] for h in ids for k in range(3)) / (3 * len(ids))
                for m in range(4)
            ]
            for v in values
        ]
        for r in tables:
            if r["group"] != name or r["family"] != "all":
                continue
            i = arms.index(r["arm"])
            j = arms.index(r["ref"])
            x = [v[i] for v in per_start]
            d = [v[i] - v[j] for v in per_start]
            avg = statistics.mean(d)
            span = 1.96 * statistics.stdev(d) / math.sqrt(len(d))
            for key, val in zip(
                ["score", "delta", "lower", "upper"],
                [statistics.mean(x), avg, avg - span, avg + span],
                strict=True,
            ):
                assert abs(float(r[key]) - val) <= 5.01e-7, (key, val, r)
    print("393216 final game scores checked for pairing and intervals")


def full():
    check_panel(
        "ablate",
        "full persistence complex deeper all aliases review sham repeat ordinary".split(),
        6,
        "persistence",
        "full",
        "functional-starts.txt",
    )
    check_panel(
        "stages",
        "start compact offline later old repeat site ordinary chain-reuse chain-sham".split(),
        3,
        "start",
        "later",
        "functional-starts.txt",
    )
    check_panel(
        "lesson",
        "start offline offline12 half96 half192 full96 full192 early6 early12".split(),
        3,
        "half192",
        "full192",
        "course-starts.txt",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions are required")
    if "--games" in sys.argv:
        full()
    elif "--final-games" in sys.argv:
        final_transcripts()
        final_scores()
    else:
        structure()
        verify_extensions()
        if (res / "final.csv").exists():
            final_scores()
