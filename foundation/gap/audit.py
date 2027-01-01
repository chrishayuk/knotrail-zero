"""Post-freeze archive checks independent of all compiled players and external engines."""

from pathlib import Path
import json, gzip, subprocess, tempfile, hashlib, math
from statistics import mean, stdev
from collections import Counter

home = Path(__file__).resolve().parent
r = home / "results"
d = home.parent / "direct" / "results"


def get(n, where=r):
    p = where / (n + ".gz")
    return json.loads(
        gzip.decompress(p.read_bytes())
        if p.exists()
        else (where / (n + ".json")).read_bytes()
    )


def score(rows):
    return [50 + 25 * (a[1] + b[1]) for a, b in rows]


def ci(x):
    values = list(x)
    m = mean(values)
    w = {256: 1.970, 6: 2.571}[len(values)] * stdev(values) / math.sqrt(len(values))
    return [round(z, 5) for z in (m, m - w, m + w)]


def key(line):
    files = [""] * 7
    for i, c in enumerate(line):
        files[int(c)] += "XO"[i % 2]

    def bits(v):
        return sum(
            (2 if y == "X" else 1) << (7 * j + i)
            for j, x in enumerate(v)
            for i, y in enumerate(x)
        )

    z = (min(bits(files), bits(files[::-1])) * 0x9E3779B97F4A7C15) % 2**64
    return z ^ (z >> 31)


def compare(detail, cases, a, b):
    t = Counter()
    for x, (_, _, _, _, s) in zip(detail, cases, strict=True):
        u, v = x[a], x[b]
        assert s[u] != None and s[v] != None
        opt = max(z for z in s if z != None)
        t["correct"] += s[v] == opt
        t["changed"] += u != v
        t["repair"] += s[u] < opt == s[v]
        t["loss"] += s[u] == opt > s[v]
    return dict(t)


def audit():
    logs = []

    def account(roots, game):
        for s, g in zip(roots, game, strict=True):
            logs.append("R " + bytes(map(int, s)).hex())
            assert len(g) == 2
            for j, (seq, val) in enumerate(g):
                logs.append(
                    "G " + bytes(map(int, seq)).hex() + " " + str(val * (-1) ** j)
                )

    seen = set()

    def include(roots):
        for s in roots:
            k = key(s)
            assert len(s) == 6 and k % 2 and k not in seen
            seen.add(k)

    dev = get("dev", d)
    include(dev)
    for prior in ["hold", "native", "scale"]:
        include(get(prior, d)["roots"])
    choice = get("choice")
    for tag, n in [("dev", 6), ("duo", 3)]:
        for i in range(n):
            for k, v in get(tag + str(i)).items():
                account(dev, v)
                assert mean(score(v)) == choice["dev"][k][i]
    assert (
        max(choice["dev"], key=lambda k: mean(choice["dev"][k]))
        == choice["chosen"]
        == "blend"
    )
    counts = [0] * 6
    for p in ["hold", "screen"]:
        z = get(p)
        include(z["roots"])
        result = json.loads((r / (p + ".json")).read_text())
        for k in z["games"][0]:
            scores = []
            for i, history in enumerate(z["games"]):
                account(z["roots"], history[k])
                scores.append(score(history[k]))
                if k in ["new", "versus"]:
                    counts[i] += sum(
                        len(seq[seat::2])
                        for pair in history[k]
                        for seat, (seq, val) in enumerate(pair)
                    )
            assert ci(map(mean, zip(*scores))) == result[k]["openings"]
            assert ci(map(mean, scores)) == result[k]["fits"]
            assert ci(scores[0]) == result[k]["build"]
        changes = [
            [a - b for a, b in zip(score(h["new"]), score(h["old"]))]
            for h in z["games"]
        ]
        assert ci(map(mean, zip(*changes))) == result["contrast"]["paired"]
        assert ci(map(mean, changes)) == result["contrast"]["by_fit"]
        print(p, result["new"]["openings"], result["contrast"]["paired"])
    assert counts == get("isolated")["decisions"]
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "verify"
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                home.parent / "rc2" / "cscan.rs",
                "-o",
                exe,
            ],
            check=True,
        )
        print(
            "independent roots, games, traces",
            subprocess.check_output(
                [exe], text=True, input="\n".join(logs) + "\n"
            ).strip(),
        )
    receipt = get("migration")
    trace = get("trace")
    before = [sum(x["values"]) for x in receipt["per_tree"]]
    after = [s - v["values"][0] for s, v in zip(before, receipt["per_tree"])]
    assert after == receipt["edits"][0]["scores"]
    assert before[3] - before[4] == 5110 and after[3] - after[4] == 4756
    for col, record in zip(trace["cols"], receipt["per_tree"]):
        assert [step[0] for step in col["steps"]] + [col["leaf"]] == record["path"][
            : len(col["steps"]) + 1
        ]
        assert col["score"] == record["sum"]
        assert col["amount"] == record["values"][0]
    for h in range(6):
        pin = get("pin" + str(h))
        for src, sha in pin["manifest"]["implementation"].items():
            assert (
                hashlib.sha256((home.parents[1] / src).read_bytes()).hexdigest() == sha
            )
    cases = get("positions")
    details = get("detail")
    for i, t in get("errors")["diagnostic"].items():
        v = compare(details, cases, 0, int(i))
        assert [v["repair"], v["loss"], v["correct"]] == [
            t["repaired"],
            t["spoiled"],
            t["correct"],
        ]
    for j in [8, 9]:
        print("pair vs middle", compare(details, cases, 6, j))
    old = get("labels", d)
    for h in range(6):
        current = get("actions" + str(h))
        count = 0
        for (root, overlap, actions, y), new in zip(old, current, strict=True):
            if not 8 <= len(root) // 2 <= 19:
                assert new == actions[1 + h]
            count += y[new] == max(v for v in y if v != None)
        assert count == get("errors")["historical"][str(2 * h + 2)]["correct"]


if __name__ == "__main__":
    audit()
