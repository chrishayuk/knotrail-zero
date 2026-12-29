"""Independent bitboard ref, effect recomputation and reproducibility checks.

Run with an ordinary Python interpreter, from the repository root. Tracked-only
checks need no external engines, Python packages, network, or fitted weights.
"""

from collections import defaultdict
import csv
import hashlib
from math import sqrt
from pathlib import Path
import runpy
from statistics import mean, stdev
import sys

root = Path("results/represent2")
freeze = root / "freeze.sha256"
prior = Path("results/represent")
lab = Path("work/represent2")
pairs = [
    ("games-arena", "openings", "games", "pairs-arena"),
    ("games-mcts", "openings", "games", "pairs-mcts"),
    ("eight", "coverage-starts", "eight", "eight-pairs"),
    ("filter-games", "coverage-starts", "filter-games", None),
    ("renewal-games", "renewal-starts", "renewal-games", "renewal-pairs"),
    ("bridge-games", "openings", "bridge", "bridge-pairs"),
    ("orders-games", "openings", "orders-results", None),
    ("label-games", "openings", "label-results", None),
    ("prefix-games", "openings", "prefix", None),
    ("factorial-games", "openings", "factorial", None),
]


def h(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def manifest():
    files = set()
    for pat in [
        "scripts/represent2*",
        "scripts/test_represent2.py",
        "neural/represent2*.py",
        "examples/relations/*.rs",
        "examples/relations_*.rs",
        "src/*.rs",
        "results/represent2/*",
        "results/represent/*.sha256",
        "results/privileged/*.sha256",
        "results/championship/*.model",
        "results/crossover/reserve.sha256",
        "scripts/cup-audit.py",
        "scripts/crossover-reserve.py",
        "scripts/*_starts.py",
        "scripts/privileged_data.py",
        "scripts/represent_*.py",
        "neural/represent_*.py",
        "neural/crossover.py",
        "neural/structure_exam.py",
        "neural/player.py",
        "neural/direct_exam.py",
        "examples/challenge.rs",
        "Cargo.lock",
        "Cargo.toml",
    ]:
        files.update(p for p in Path(".").glob(pat) if p.is_file() and p != freeze)
    return "".join(f"{h(p)}  {p}\n" for p in sorted(files))


def ledger(path, local):
    n = 0
    for row in path.read_text().splitlines():
        digest, s = row.split(maxsplit=1)
        p = Path(s)
        assert not p.is_absolute() and ".." not in p.parts
        if not local and p.parts[0] == "work":
            continue
        assert h(p) == digest, p
        n += 1
    return n


def csv_rows(name, folder=root):
    with (folder / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def won(b):
    # Seven bits in each column, including a zero guard bit.
    for d in (1, 6, 7, 8):
        z = b & (b >> d)
        if z & (z >> (2 * d)):
            return True
    return False


def terminal(s):
    assert 7 <= len(s) <= 42
    side = [0, 0]
    tops = list(range(0, 49, 7))
    for i, ch in enumerate(s):
        c = ord(ch) - 48
        assert 0 <= c <= 6 and tops[c] < 7 * c + 6
        side[i % 2] |= 1 << tops[c]
        tops[c] += 1
        if won(side[i % 2]):
            assert i + 1 == len(s)
            return i % 2
    assert len(s) == 42
    return None


def score(s, start, i):
    assert s.startswith(start)
    w = terminal(s)
    return 1 if w is None else 2 * int(i % 2 != w)


def interval(x):
    y = mean(x)
    d = 1.96 * stdev(x) / sqrt(len(x))
    return y, y - d, y + d


def near(x, y):
    assert abs(float(x) - y) < 0.0000051, (x, y)


def gamecheck(files):
    name, starts, metric, pair = files
    tag = "mcts" if name == "games-mcts" else "arena"
    roots = (root / (starts + ".txt")).read_text().splitlines()
    assert len(roots) == len(set(roots)) == 512
    results = csv_rows(metric)
    cached = csv_rows(pair) if pair else []
    if pair:
        assert [r["opening"] for r in cached] == roots
    raw = {}
    subset = set()
    for line in (root / (name + ".txt")).read_text().splitlines():
        p, t, k, z, w, d, loss, bit, *games = line.split()
        assert (p, t, z) == (
            ("mcts", "100", "0") if tag == "mcts" else ("ARENA", "0", "0")
        )
        assert k not in raw and len(games) == len(bit) == 1024
        q = [score(s, roots[i // 2], i) for i, s in enumerate(games)]
        assert "".join(str(2 - v) for v in q) == bit
        assert list(map(int, (w, d, loss))) == [q.count(i) for i in range(3)]
        x = [25 * (q[i] + q[i + 1]) for i in range(0, len(q), 2)]
        (row,) = [
            r
            for r in results
            if r.get("model", r.get("entry", r.get("name"))) == k
            and r.get("opponent", tag) == tag
            and r.get("plies", "all") == "all"
        ]
        if "wins" in row or "won" in row:
            cols = (
                ("won", "drawn", "lost")
                if "won" in row
                else ("wins", "draws", "losses")
            )
            assert [int(row[c]) for c in cols] == [q.count(i) for i in [2, 1, 0]]
        for field, v in zip(
            (
                ("arena" if "arena" in row else "pct"),
                ("low" if "low" in row else "lo"),
                ("high" if "high" in row else "hi"),
            ),
            interval(x),
            strict=True,
        ):
            near(row[field], v)
        raw[k] = x
        if pair:
            assert [float(r[k]) for r in cached] == x
        subset.add(tuple(games))
    print(
        name, len(raw) * 1024, "games", len(subset), "distinct transcripts", flush=True
    )
    return raw


def check_contrasts(raw, tag):
    # These are keyed by the entrants, deliberately independent of table order.
    groups = {
        "visits": [("self-" + s, "own-match-" + s) for s in ["307051", "307052"]],
        "replicas": [
            ("primary", "matched-0"),
            ("repeat-1", "matched-1"),
            ("repeat-2", "matched-2"),
        ],
    }
    for r in csv_rows("contrasts"):
        if r["opponent"] != tag:
            continue
        pairs0 = groups.get(r["candidate"], [(r["candidate"], r["reference"])])
        x = [mean([raw[a][i] - raw[b][i] for a, b in pairs0]) for i in range(512)]
        for c, v in zip(["pct", "lower", "upper"], interval(x), strict=True):
            near(r[c], v)


def check_crossed(arena):
    for r in csv_rows("orders-mean"):
        estimates = []
        for i in range(512):
            estimates.append(
                mean(
                    [
                        arena[f"order-{r['candidate']}-{seed}"][i]
                        - arena[f"order-{r['baseline']}-{seed}"][i]
                        for seed in (307140, 307141)
                    ]
                )
            )
        for k, x in zip(("pct", "low", "high"), interval(estimates), strict=True):
            near(r[k], x)
    for r in csv_rows("label-delta") + csv_rows("orders-delta"):
        v = [
            a - b
            for a, b in zip(arena[r["candidate"]], arena[r["baseline"]], strict=True)
        ]
        for col, x in zip(("pct", "low", "high"), interval(v), strict=True):
            near(r[col], x)
    for r in csv_rows("prefix"):
        for name, controls in [
            (r["name"].removesuffix("-prefix"), ("vs_base", "base_lo", "base_hi")),
            ("primary", ("vs_primary", "primary_lo", "primary_hi")),
        ]:
            diff = [a - b for a, b in zip(arena[r["name"]], arena[name], strict=True)]
            for k, v in zip(controls, interval(diff), strict=True):
                near(r[k], v)
    arms = {
        "raw": ["matched-0", "matched-1", "matched-2"],
        "raw_rules": ["matched-0-rules", "matched-1-rules", "matched-2-rules"],
        "linked": ["ungated", "bare-1", "bare-2"],
        "linked_rules": ["primary", "repeat-1", "repeat-2"],
    }
    parts = {
        "score_gain_plain": ("linked", "raw"),
        "score_gain_rules": ("linked_rules", "raw_rules"),
        "rule_gain_raw": ("raw_rules", "raw"),
        "rule_gain_linked": ("linked_rules", "linked"),
        "interaction": ("score_gain_rules", "score_gain_plain"),
    }
    measures = {
        k: [mean(x) for x in zip(*(arena[f] for f in names), strict=True)]
        for k, names in arms.items()
    }
    for k, (left, right) in parts.items():
        measures[k] = [
            a - b for a, b in zip(measures[left], measures[right], strict=True)
        ]
    for r in csv_rows("factorial-mean"):
        for k, v in zip(
            ("arena", "lo", "hi"), interval(measures[r["contrast"]]), strict=True
        ):
            near(r[k], v)


def proofs():
    expected = None
    count = failed = 0
    wins = {}
    for name in [
        "proofs",
        "horizon-proofs",
        "filter-proofs",
        "renewal-proofs",
        "orders-proofs",
        "label-proofs",
        "prefix-proofs",
        "factorial-proofs",
        "verification",
    ]:
        groups = defaultdict(dict)
        for line in (root / (name + ".txt")).read_text().splitlines():
            k, s, flag, n, path = line.split()
            assert s not in groups[k] and 26 <= len(s) < 42 and int(n) > 0
            assert flag in ("W", "F")
            groups[k][s] = flag
            count += 1
            if flag == "F":
                if name in ("proofs", "prefix-proofs", "label-proofs", "orders-proofs"):
                    assert path.startswith(s)
                    game = path
                else:
                    assert set(path) <= set("1234567")
                    game = s + path.translate(str.maketrans("1234567", "0123456"))
                assert terminal(game) != len(s) % 2
                failed += 1
            else:
                assert path == "-"
        for k, g in groups.items():
            if expected is None:
                expected = set(g)
                assert len(expected) == 855
            assert set(g) == expected
            if name == "proofs":
                wins[k] = {s for s in g if g[s] == "W"}
            elif k in wins:
                assert wins[k] == {s for s in g if g[s] == "W"}
    base = wins["refit-local"]
    for r in csv_rows("strategies"):
        a = wins[r["model"]]
        assert (len(a), len(a & base), len(base - a)) == tuple(
            int(r[x]) for x in ("guaranteed", "retained", "lost")
        )
    assert wins["ungated"] <= wins["primary"]
    print("strategy records", count, "defences replayed", failed, flush=True)


def export_clusters():
    """Keep sufficient statistics for the fresh intervals without any labels."""
    offset = len(Path("work/privileged/holdout.txt").read_text().splitlines()) + 6705
    choices = dict(
        line.split() for line in (root / "decisions.txt").read_text().splitlines()
    )
    starts = (root / "openings.txt").read_text().splitlines()
    counts = [[opening, 0] + [0] * len(choices) for opening in starts]
    boards = (lab / "fresh.txt").read_text().splitlines()
    labels = (lab / "outcomes.txt").read_text().splitlines()
    for index, (item, data) in enumerate(zip(boards, labels, strict=True), offset):
        cluster, _, pos = item.split()
        s, v = data.split()
        row = counts[int(cluster)]
        assert s == pos and s.startswith(row[0])
        if len(set(v) - {"X"}) < 2:
            continue
        row[1] += 1
        best = max(v, key="XLDW".index)
        for k, moves in enumerate(choices.values(), 2):
            row[k] += int(v[int(moves[index])] == best)
    return (
        ",".join(["opening", "eligible", *choices])
        + "\n"
        + "".join(",".join(map(str, row)) + "\n" for row in counts)
    )


def clusters(local):
    if local:
        assert (root / "fresh-counts.csv").read_text() == export_clusters()
    rows = csv_rows("fresh-counts")
    assert [r["opening"] for r in rows] == (
        root / "openings.txt"
    ).read_text().splitlines()
    n = [int(r["eligible"]) for r in rows]
    assert len(n) == 512 and sum(n) == 5473
    estimates = csv_rows("fresh-intervals")
    for est in estimates:
        ref = est["reference"]
        diff = [
            int(r[est["model"]]) - (0 if ref == "accuracy" else int(r[ref]))
            for r in rows
        ]
        rate = sum(diff) / sum(n)
        residuals = [v - m * rate for v, m in zip(diff, n, strict=True)]
        se = stdev(residuals) * sqrt(len(n)) / sum(n)
        assert int(est["n"]) == sum(n)
        for col, x in zip(
            ("pct", "low", "high"),
            (rate, rate - 1.96 * se, rate + 1.96 * se),
            strict=True,
        ):
            near(est[col], 100 * x)
    print("fresh estimates from opening counts", len(estimates), flush=True)


def histories():
    # Only derive the same exclusion keys. No policy sees a reserved position.
    assert Path("results/crossover/reserve.sha256").exists()
    env = runpy.run_path("scripts/crossover-reserve.py")
    key = env["key"]
    seen = set(env["used"])
    for name in ("openings", "coverage-starts", "renewal-starts"):
        for s in (root / (name + ".txt")).read_text().splitlines():
            assert key(s[:6]) not in seen and key(s[:8]) not in env["used"]
            seen.add(key(s[:6]))
    assert h(lab / "examples.txt") == h(Path("work/represent/examples.txt"))
    games = [r.split()[-1] for r in (lab / "fresh.txt").read_text().splitlines()]
    ys = [r.split() for r in (lab / "outcomes.txt").read_text().splitlines()]
    assert games == [s for s, _ in ys]
    assert len(games) == len(set(map(key, games))) == 10717
    assert sum(len(set(v) - {"X"}) > 1 for s, v in ys) == 5473
    # Independently recompute fresh decisions in the published aggregate table.
    answers = {
        r["model"]: r
        for r in csv_rows("accuracy")
        if r["sample"] == "fresh" and r["stratum"] == "all"
    }
    offset = (
        sum(1 for _ in Path("work/privileged/holdout.txt").read_text().splitlines())
        + 6705
    )
    for line in (root / "decisions.txt").read_text().splitlines():
        name, allmoves = line.split()
        good = 0
        for (s, v), c in zip(ys, allmoves[offset : offset + len(ys)], strict=True):
            assert v[int(c)] != "X"
            if len(set(v) - {"X"}) > 1:
                good += v[int(c)] == max(v, key="XLDW".index)
        assert good == int(answers[name]["optimal"]), name
    print("All three opening groups disjoint by reflected six-ply position")


def verify(local):
    if local:
        histories()
    headers = [f for f in sorted(root.glob("*.sha256")) if f != freeze]
    if local:
        headers += sorted(prior.glob("*.sha256"))
    print("ledger entries", sum(ledger(f, local) for f in headers), flush=True)
    n = 0
    arena = {}
    for path in root.glob("*.csv"):
        with path.open() as stream:
            header = next(csv.reader(stream))
            assert len(header) == len(set(header)), path
    for f in pairs:
        vectors = gamecheck(f)
        if f[0].startswith("games-"):
            check_contrasts(vectors, f[0][6:])
        if f[0] in (
            "games-arena",
            "factorial-games",
            "prefix-games",
            "label-games",
            "orders-games",
        ):
            assert not arena.keys() & vectors.keys()
            arena.update(vectors)
        n += len(vectors) * 1024
    check_crossed(arena)
    clusters(local)
    proofs()
    print("recorded games", n, "including duplicated controls", flush=True)


def compare(previous):
    # Time, memory and the time-dependent inspector vary across hosts.
    n = 0
    for p in sorted((previous / root).iterdir()):
        if (
            p.suffix not in (".json", ".txt", ".csv", ".sha256")
            or p == previous / freeze
        ):
            continue
        actual = root / p.name
        if p.stem in ("training", "timing", "audit", "rebuild", "schedule-timing"):
            continue
        if p.stem in ("learning", "cost", "control", "packing-test", "schedule"):

            def stable(folder):
                return [
                    {
                        k: v
                        for k, v in r.items()
                        if not k.endswith(("_us", "_s"))
                        and k not in ("median_saving_pct", "min_pct", "max_pct")
                    }
                    for r in csv_rows(p.stem, folder)
                ]

            assert stable(root) == stable(previous / root), p
        else:
            assert h(p) == h(actual), p
        n += 1
    print("unchanged deterministic outputs", n)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    action = sys.argv[1]
    if action == "counts":
        with (root / "fresh-counts.csv").open("x") as f:
            f.write(export_clusters())
    elif action == "seal":
        with freeze.open("x") as f:
            f.write(manifest())
    elif action == "compare":
        verify(True)
        compare(Path(sys.argv[2]))
    elif action in ("check", "local", "audit"):
        if action != "audit":
            assert freeze.read_text() == manifest(), "Tracked study checksum mismatch"
        verify(action != "check")
    else:
        raise ValueError(action)
