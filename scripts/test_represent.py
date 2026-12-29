"""Representation tests on artificial leaves, boards and action preferences."""

import unittest
from itertools import permutations
import numpy as np
import torch
from represent_structure import pack, unpack, dtype
from represent_reduce import reduce_row
from represent_control import inputs, loss


class Tables(unittest.TestCase):
    def test_dense_sparse_and_shared(self):
        rng = np.random.default_rng(8)
        items = np.zeros(3, dtype=dtype)
        items["refs"][:] = np.arange(4)
        items["leaves"][0] = rng.normal(size=256)
        items["leaves"][1, 43] = -0.0
        items["leaves"][2] = np.tile([1, 2, 3, 4], 64)
        self.assertEqual(unpack(pack(items)), items.tobytes())

    def test_eliminate_unused_input(self):
        leaves = np.tile(np.arange(4, dtype=np.float32), 64).view("<u4")
        for order in permutations(range(4)):
            cost, n, j, nodes = reduce_row(leaves, order)
            self.assertEqual((cost, n, j), (1, 1, 0))
            self.assertEqual(nodes[0][0], 3)
            self.assertEqual([~v for v in nodes[0][1:]], leaves[:4].tolist())

    def test_sides_and_landings(self):
        a, b, c = inputs(["001", "665", "000000"]).numpy()
        np.testing.assert_array_equal(a[:, :, ::-1], b)
        self.assertEqual((a[1, 0, 0], a[0, 1, 0], a[1, 0, 1]), (1, 1, 1))
        self.assertEqual(a[2, 2, 0], 1)
        self.assertEqual(c[2, :, 0].sum(), 0)
        self.assertEqual(c[2].sum(), 6)

    def test_pair_weighting(self):
        z = torch.zeros((1, 7), requires_grad=True)
        weights = torch.zeros((1, 7, 7))
        weights[0, 3, 2] = weights[0, 4, 2] = 0.5
        value = loss(z, weights)
        self.assertEqual(value.item(), 0.5)
        value.backward()
        self.assertEqual(z.grad.tolist(), [[0, 0, 1, -0.5, -0.5, 0, 0]])


if __name__ == "__main__":
    unittest.main()
