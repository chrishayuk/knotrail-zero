import unittest
from pathlib import Path
import numpy as np
import torch
from player import Network, SIZES, load, position, planes, result, search, legal, play
from train import selfplay
from serve import think


class ReferenceTests(unittest.TestCase):
    def test_legal_and_terminal(self):
        self.assertNotIn(0, legal(position("000000")))
        for line in ["0101010", "0011223", "0112522353433"]:
            x = position(line)
            self.assertEqual(result(x), -1)
            self.assertEqual(
                result(position("".join(str(6 - int(a)) for a in line))), -1
            )
            with self.assertRaises(ValueError):
                position(line + "0")
        self.assertTrue(
            np.array_equal(
                planes([position("01334")])[:, :, :, ::-1], planes([position("65332")])
            )
        )

    def test_backup_both_perspectives(self):
        m = Network("XS").eval()
        for p in m.parameters():
            p.data.zero_()
        roots = search(m, [position("010101"), position("616161")], 100)
        for root, c in zip(roots, [0, 6]):
            self.assertEqual(sum(root.visits()), 99)
            self.assertEqual(root.choice(), c)
            self.assertEqual(root.children[c].w, -root.children[c].n)
            self.assertGreater(root.w, 0)

    def test_outcome_targets(self):
        torch.manual_seed(777)
        rows = selfplay(Network("XS"), np.random.default_rng(234), 4, 12)
        for i, (s, p, z) in enumerate(rows):
            self.assertAlmostEqual(p.sum(), 1.0)
            self.assertTrue(all(c in legal(s) for c in np.flatnonzero(p)))
            if i == 0 or rows[i - 1][0] == (0, 0):
                self.assertTrue(any(result(play(s, c)) == -z for c in legal(s)))
            else:
                b, _, last = rows[i - 1]
                self.assertIn(b, [play(s, c) for c in legal(s)])
                self.assertEqual(z, -last)

    def test_bundled(self):
        for size in SIZES:
            p = Path(__file__).with_name(size + ".npz")
            m = load(size, p)
            for sims in (0, 16):
                one = think(m, "0123", sims)
                batch = search(m, [position("0123"), position("010101")], sims)
                self.assertEqual(one["best"], batch[0].choice())
                self.assertEqual(one["simulations"], sims)
                self.assertEqual(sum(batch[0].visits()), max(0, sims - 1))


if __name__ == "__main__":
    unittest.main()
