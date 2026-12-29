"""Check action alignment, tie treatment and board identity without any solver files."""

import unittest
import numpy as np
from privileged_data import key
from privileged_fit import objective, reg


class Diagnostic(unittest.TestCase):
    def setUp(self):
        self.features = np.eye(3)
        self.legal = np.array([[True, False, True, True]])
        self.best = np.array([[True, False, False, True]])
        self.visits = np.array([[0.25, 0.0, 0.5, 0.25]])

    def loss(self, kind, mask=None):
        return objective(
            self.features,
            self.legal,
            self.best if mask is None else mask,
            self.visits,
            kind,
        )

    def test_all_best_moves_outrank_one_worse(self):
        value, grad = self.loss("exact")(np.zeros(3))
        self.assertAlmostEqual(value, 0.5)
        np.testing.assert_allclose(grad, [-0.5, 1, -0.5])
        w = np.array([2.0, 0.0, 1.0])
        self.assertAlmostEqual(self.loss("exact")(w)[0], 0.5 * reg * (w @ w))

    def test_ties_have_no_target(self):
        for kind in ("exact", "mass"):
            value, grad = self.loss(kind, self.legal)(np.zeros(3))
            self.assertAlmostEqual(value, 0.0)
            np.testing.assert_allclose(grad, 0.0)

    def test_probabilities_exclude_illegal_moves(self):
        for kind, target in [
            ("visits", self.visits[0, self.legal[0]]),
            ("mass", [0.5, 0, 0.5]),
        ]:
            loss, grad = self.loss(kind)(np.zeros(3))
            self.assertAlmostEqual(loss, np.log(3 if kind == "visits" else 1.5))
            np.testing.assert_allclose(grad, 1 / 3 - np.array(target))

    def test_board_identity(self):
        self.assertEqual(key("0123"), key("2301"))
        self.assertEqual(key("0123"), key("6543"))
        self.assertNotEqual(key("0123"), key("1023"))


if __name__ == "__main__":
    unittest.main()
