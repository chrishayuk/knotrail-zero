"""Cross-check the actual trainer using a grid referee and observed optimiser steps."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

import numpy as np
import torch
import train
from player import Network, search, position


def grid_result(s):
    cells = {
        (c, r): who
        for who, mask in enumerate(s)
        for c in range(7)
        for r in range(6)
        if mask & (1 << (7 * c + r))
    }
    for (c, r), side in cells.items():
        for x, y in ((1, 0), (0, 1), (1, 1), (1, -1)):
            if all(cells.get((c + i * x, r + i * y)) == side for i in range(1, 4)):
                return 1 if side == 0 else -1
    return 0 if len(cells) == 42 else None


class Qualification(unittest.TestCase):
    def test_actual_targets(self):
        torch.manual_seed(55)
        seen = []

        def observe(*args):
            roots = search(*args)
            for root in roots:
                counts = np.array(
                    [root.children[m].n if m in root.children else 0 for m in range(7)]
                )
                self.assertEqual(counts.sum(), 15)
                seen.append((root.s, tuple(counts / 15)))
            return roots

        played = []

        def advance(s, c):
            child = train_play(s, c)
            played.append((s, child))
            return child

        train_play = train.play
        with (
            patch.object(train, "search", observe),
            patch.object(train, "play", advance),
        ):
            data = train.selfplay(Network("XS"), np.random.default_rng(55), 32, 16)
        self.assertCountEqual(seen, [(s, tuple(p)) for s, p, _ in data])
        games = []
        game = []
        for row in data:
            game.append(row)
            if row[0] == (0, 0):
                games.append(game[::-1])
                game = []
        self.assertFalse(game)
        self.assertEqual(len(games), 32)
        # Finish order breaks ties by active game order. Verify every winner and
        # every target sign from the terminal board, independent of bitboard result().
        terminal = [(s, t) for s, t in played if grid_result(t) is not None]
        self.assertEqual(len(terminal), 32)
        for game, (last, t) in zip(games, terminal):
            self.assertEqual(game[-1][0], last)
            for remaining, (s, p, z) in enumerate(reversed(game), 1):
                self.assertEqual(z, grid_result(t) * (-1) ** remaining)
                self.assertIsNone(grid_result(s))

    def test_expansion_and_signs(self):
        m = Network("XS").eval()
        for p in m.parameters():
            p.data.zero_()
        m.value[-2].bias.data.fill_(0.4)
        a, b = [
            search(m, [position("")], 2, gen)[0]
            for gen in (None, np.random.default_rng(7))
        ]
        self.assertNotEqual(a.prior, b.prior)
        self.assertAlmostEqual(sum(b.prior.values()), 1, places=6)
        self.assertAlmostEqual(a.w, 0)
        self.assertAlmostEqual(
            next(iter(a.children.values())).w, np.tanh(0.4), places=6
        )
        self.assertEqual(len(search(m, [position("")], 32)[0].children), 7)

    def test_replay_and_updates(self):
        sizes = []
        calls = []
        steps = []
        orig = train.selfplay
        original_step = torch.optim.AdamW.step

        class Trace:
            def __init__(self, seed):
                self.rng = generator(seed)

            def __getattr__(self, key):
                return getattr(self.rng, key)

            def integers(self, n, size):
                calls.append((n, size))
                return self.rng.integers(n, size=size)

        def sample(*args):
            data = orig(*args)
            sizes.append(len(data))
            return data

        def step(opt):
            params = opt.param_groups[0]["params"]
            self.assertTrue(all(torch.isfinite(p.grad).all() for p in params))
            before = [p.detach().clone() for p in params]
            original_step(opt)
            steps.append([not torch.equal(a, b) for a, b in zip(before, params)])

        generator = np.random.default_rng
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(
                sys,
                "argv",
                [
                    "train",
                    "XS",
                    str(Path(tmp) / "fit"),
                    "--generations",
                    "4",
                    "--games",
                    "4",
                ],
            ),
            patch.object(train, "selfplay", sample),
            patch.object(np.random, "default_rng", Trace),
            patch.object(torch.optim.AdamW, "step", step),
            redirect_stdout(StringIO()),
        ):
            train.main()
        self.assertEqual(
            calls,
            [
                (sum(sizes[max(g - 2, 0) : g + 1]), 64)
                for g in range(4)
                for _ in range(32)
            ],
        )
        self.assertTrue(np.any(steps, axis=0).all())


if __name__ == "__main__":
    unittest.main()
