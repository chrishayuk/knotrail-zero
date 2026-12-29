"""Standalone evidence audit, with an optional replay using the local fits."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import unittest

from discover import expand, root, run, winning
from discover_exam import ci, frozen
from discover_witness import board, wins
from represent2_integrity import terminal
from represent2_self import key


def rows(name):
    return list(csv.DictReader((root / f"{name}.csv").read_text().splitlines()))


def evidence():
    records = rows("counterfactual")
    failed = {r["root"]: r["old_reply"] for r in records if r["old"] == "F"}
    late = rows("refutations")
    assert {r["root"] for r in late} == {r["root"] for r in records if r["old"] == "?"}
    failed.update({r["root"]: r["path"] for r in late if r["path"] != "-"})
    return records, failed


class Audit(unittest.TestCase):
    def test_geometry(self):
        records = rows("geometry")
        self.assertEqual(len(records), 96)
        for row in records:
            dim, length, _ = row["game"].split("-")
            w, h = map(int, dim.split("x"))
            expected = winning(w, h, int(length[1:]))
            found = expand(w, h, [int(x, 16) for x in row["masks"].split("/") if x])
            self.assertEqual(
                (len(expected - found), len(found - expected), int(expected == found)),
                tuple(int(row[n]) for n in ("missing", "extra", "exact")),
            )
        counts = Counter(int(r["n"]) for r in records if r["exact"] == "1")
        self.assertEqual(counts, {128: 16, 512: 21, 2048: 21})
        checks = [
            r
            for r in rows("placements")
            if r["seed"] == "308001" and "k7" not in r["game"]
        ]
        self.assertEqual(sum(int(r["fp"]) + int(r["fn"]) for r in checks), 0)
        self.assertEqual(sum(int(r["tn"]) + int(r["tp"]) for r in checks), 522351)

    def test_pairs(self):
        pairs = rows("pairs")
        self.assertEqual(len(set(key(r["opening"]) for r in pairs)), 256)
        byname = {r["name"]: r for r in rows("matches")}
        for line in (root / "games.txt").read_text().splitlines():
            _, _, name, _, losses, d, w, score, *games = line.split()
            self.assertEqual(len(games), 512)
            self.assertEqual(
                [score.count(c) for c in "210"], [int(losses), int(d), int(w)]
            )
            for i, s in enumerate(games):
                self.assertTrue(s.startswith(pairs[i // 2]["opening"]))
                x = terminal(s)
                self.assertEqual(int(score[i]), 1 if x is None else 2 * int(i % 2 == x))
            vals = [
                25 * (4 - int(score[2 * i]) - int(score[2 * i + 1])) for i in range(256)
            ]
            self.assertEqual(vals, [float(r[name]) for r in pairs])
            self.assertEqual(
                ci(vals), [float(byname[name][k]) for k in ("pct", "lo", "hi")]
            )
            self.assertEqual(
                ci([v - float(p["filter"]) for v, p in zip(vals, pairs, strict=True)]),
                [float(byname[name][k]) for k in ("vs_filter", "delta_lo", "delta_hi")],
            )

    def test_proofs(self):
        for panel in ("new", "old"):
            statuses = {}
            for line in (root / f"{panel}-proofs.txt").read_text().splitlines():
                name, s, flag, _, path = line.split()
                self.assertIn(flag, ["W", "F"])
                group = statuses.setdefault(name, {})
                self.assertNotIn(s, group)
                group[s] = flag
                if flag == "F":
                    self.assertNotEqual(
                        terminal(s + "".join(str(int(x) - 1) for x in path)), len(s) % 2
                    )
            for summary in rows("guarantees"):
                if summary["panel"] != panel:
                    continue
                name = summary["name"]
                prior = "plain" if name in ("plain", "filter") else "filter"
                self.assertEqual(statuses[name].keys(), statuses[prior].keys())
                a, b = [
                    {k for k, v in statuses[n].items() if v == "W"}
                    for n in [prior, name]
                ]
                self.assertEqual(
                    [len(statuses[name]), len(b), len(a & b), len(a - b), len(b - a)],
                    [
                        int(summary[k])
                        for k in ("roots", "wins", "retained", "lost", "acquired")
                    ],
                )

    def test_witnesses(self):
        records, failed = evidence()
        recovered = 0
        for row in records:
            s = row["root"]
            if s in failed:
                self.assertEqual(row["before"], failed[s][0])
                self.assertNotEqual(terminal(s + failed[s]), len(s) % 2)
                recovered += row["new"] == "W"
            if row["new"] == "F":
                for c in board(s)[2]:
                    own, other, legal = board(s + c)
                    self.assertFalse(wins(other))
                    self.assertTrue(any(wins(own | p) for p in legal.values()))
            if row["new"] == "W":
                s += row["after"]
                opp, me, legal = board(s)
                if wins(me):
                    continue
                self.assertTrue(legal)
                for c, m in legal.items():
                    self.assertFalse(wins(opp | m))
                    self.assertTrue(any(wins(me | u) for u in board(s + c)[2].values()))
        self.assertEqual(recovered, 61)
        self.assertEqual(len(records), 206)

    def test_locks(self):
        for file in ["players.sha256", "evidence.sha256"]:
            for s in (root / file).read_text().splitlines():
                digest, k = s.split()
                if k.startswith("work/") and not Path(k).exists():
                    continue
                self.assertEqual(
                    hashlib.sha256(Path(k).read_bytes()).hexdigest(), digest, k
                )

    @unittest.skipUnless(
        Path(json.loads((root / "models.json").read_text())["prior"][0]).exists()
        and Path("target/release/examples/discover_chain").exists()
        and Path("work/discover/308005.train").exists(),
        "needs local weights",
    )
    def test_actual_actions(self):
        spec = frozen()
        records, failed = evidence()
        check = []
        for s, path in failed.items():
            t = s + path
            check.extend((t[:j], t[j]) for j in range(len(s), len(t), 2))
        self.assertEqual(
            run("discover_chain", ["play", *spec["filter"]], (s for s, m in check)),
            [m for s, m in check],
        )
        roots = [r["root"] for r in records if r["new"] == "W"]
        lines = run("discover_chain", ["verify", *spec["full"]], roots)
        self.assertTrue(all(p.split()[1] == "W" for p in lines))
        self.assertEqual(len(lines), 195)
        print("Verified old actions", len(check), "and new wins", len(lines))


if __name__ == "__main__":
    unittest.main()
