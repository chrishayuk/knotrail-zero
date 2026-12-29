"""REPRESENT extension invariants. Does not run training or need solver binaries."""

import unittest
from pathlib import Path
from itertools import combinations
import numpy as np

from represent2_audit import normalized, select
from represent2_certificate import safe_rules, paths
from represent2_integrity import (
    terminal,
    score,
    won,
    interval,
    csv_rows,
    check_contrasts,
)
from represent2_replay import fields, geometry
from represent2_report import grouped
from represent2_pack import organize


class IndependentChecks(unittest.TestCase):
    def test_winner_and_student_perspective(self):
        line = "0616253"
        self.assertEqual(terminal(line), 0)
        self.assertEqual(score(line, "061625", 0), 0)
        self.assertEqual(score(line, "061625", 1), 2)
        for s in (line + "0", "0000001", "7" + line, "0000000"):
            with self.assertRaises(AssertionError):
                terminal(s)

    def test_no_column_wrap_and_all_directions(self):
        allowed = paths()
        for points in combinations(range(42), 4):
            bits = sum(1 << (i % 7 * 7 + i // 7) for i in points)
            self.assertEqual(won(bits), points in allowed)

    def test_draw_uses_half_points(self):
        text = Path("results/represent2/games-arena.txt").read_text().splitlines()[0]
        *_, bits = text.split()[:8]
        i = bits.index("1")
        s = text.split()[8 + i]
        self.assertIsNone(terminal(s))
        self.assertEqual(score(s, s[:6], i), 1)

    def test_crossed_means_pair_by_opening(self):
        for opponent in ("arena", "mcts"):
            sample = csv_rows("pairs-" + opponent)
            players = {
                k: [float(r[k]) for r in sample] for k in sample[0] if k != "opening"
            }
            check_contrasts(players, opponent)
            wrong = players.copy()
            wrong["repeat-2"] = [0.0] * 512
            with self.assertRaises(AssertionError):
                check_contrasts(wrong, opponent)

    def test_ratio_by_cluster(self):
        rng = np.random.default_rng(812)
        x = rng.integers(-1, 2, size=512)
        ids = np.arange(512)
        con = np.ones(512, dtype=bool)
        estimate = grouped(x, con, ids)
        np.testing.assert_allclose(estimate, interval(100.0 * x), atol=5.1e-6)
        self.assertEqual(
            estimate, grouped(np.tile(x, 3), np.tile(con, 3), np.tile(ids, 3))
        )

    def test_contradiction_and_orbit(self):
        masks = select("full", 2938)
        (extra,) = select("128", 361) - masks
        for row in csv_rows("contradictions"):
            points = [int(x) for x in row["cells"].split("/")]
            self.assertEqual(normalized(points), extra)
            self.assertEqual(normalized([i + 6 - 2 * (i % 7) for i in points]), extra)
            occupied = []
            h = [0] * 7
            for q, c in enumerate(map(int, row["line"])):
                if q % 2 == int(row["role"]):
                    occupied.append(c + h[c] * 7)
                h[c] += 1
            self.assertLessEqual(set(points), set(occupied))
        edges = geometry(b"".join(int(m).to_bytes(8, "little") for m in sorted(masks)))
        self.assertEqual(set(map(tuple, edges)), paths())

    def test_recovered_program_and_opposite_role(self):
        code = [
            tuple(map(int, r.split()[:2]))
            for r in Path("results/represent2/gate-spread-0.txt")
            .read_text()
            .splitlines()
        ]
        self.assertEqual(safe_rules("spread", code), "finish_then_prevent")
        self.assertEqual(safe_rules("spread", code[::-1]), "unclassified")
        self.assertEqual(safe_rules("spread", [(code[0][0], 15)]), "unclassified")
        edges = geometry(
            b"".join(m.to_bytes(8, "little") for m in sorted(select("full", 2938)))
        )
        seq = ["061625", "06162", "605041", "60504"]
        i, j, f = fields(seq, edges)
        for k, c in enumerate((3, 3, 3, 3)):
            address = code[k % 2][0]
            self.assertGreater(f[(i == k) & (j == c), address].item(), 0)
            self.assertEqual(f[(i == k) & (j != c), address].sum(), 0)

    def test_shared_addresses_preserve_inputs(self):
        rows = [([8, 7, 5], None), ([5, 7, 2], None), ([5, 7, 8], None)]
        inputs, expansion, joins, program = organize(rows)
        self.assertEqual(inputs, [2, 5, 7, 8])
        self.assertEqual(len(joins), 2)
        for p, (refs, _) in zip(program, rows, strict=True):
            self.assertCountEqual((x for slot in p for x in expansion[slot]), refs)


if __name__ == "__main__":
    unittest.main()
