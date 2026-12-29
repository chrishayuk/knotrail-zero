"""Train independently from empty boards. Write plain NumPy arrays and resource logs."""

import argparse
import resource
import time
from pathlib import Path
from collections import deque
from player import Network, SIZES, search, planes, play, result
import torch
import numpy as np


def selfplay(net, rng, games, sims):
    active = [((0, 0), []) for _ in range(games)]
    data = []
    net.eval()
    while active:
        roots = search(net, [s for s, _ in active], sims, rng)
        following = []
        for root, (s, history) in zip(roots, active):
            p = np.array(root.visits(), float) / (sims - 1)
            a = int(rng.choice(7, p=p)) if len(history) < 10 else root.choice()
            history.append((s, p))
            child = play(s, a)
            z = result(child)
            if z is None:
                following.append((child, history))
            else:
                for b, pi in reversed(history):
                    z = -z
                    data.append((b, pi, z))
        active = following
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("size", choices=SIZES)
    parser.add_argument("out", type=Path)
    parser.add_argument("--generations", type=int, default=8)
    parser.add_argument("--games", type=int, default=32)
    parser.add_argument("--sims", type=int, default=16)
    parser.add_argument("--seed", type=int, default=246001)
    parser.add_argument("--cpu", type=float, default=0)
    args = parser.parse_args()
    assert args.sims >= 2
    args.out.mkdir(parents=True, exist_ok=False)
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    net = Network(args.size).to(memory_format=torch.channels_last)
    optim = torch.optim.AdamW(net.parameters(), lr=0.002, weight_decay=0.0001)
    memory = deque(maxlen=3)
    start = time.process_time()
    print(
        "generation games new_positions updates loss cpu_seconds peak_rss parameters",
        flush=True,
    )
    steps = 0
    gen = 0
    while gen < args.generations or time.process_time() - start < args.cpu:
        gen += 1
        data = selfplay(net, rng, args.games, args.sims)
        memory.append(data)
        b, p, z = zip(*(r for chunk in memory for r in chunk))
        x = planes(b)
        p, z = np.array(p, np.float32), np.array(z, np.float32)
        net.train()
        for _ in range(32):
            ids = rng.integers(len(b), size=64)
            board, target = x[ids], p[ids]
            flip = rng.random(64) < 0.5
            board[flip] = board[flip, :, :, ::-1]
            target[flip] = target[flip, ::-1]
            logits, v = net(
                torch.from_numpy(board).contiguous(memory_format=torch.channels_last)
            )
            loss = (
                -(logits.log_softmax(1) * torch.from_numpy(target)).sum(1)
                + (v - torch.from_numpy(z[ids])) ** 2
            ).mean()
            optim.zero_grad()
            loss.backward()
            optim.step()
            steps += 1
        assert torch.isfinite(loss)
        np.savez(
            args.out / f"{gen}.npz",
            **{k: v.numpy() for k, v in net.state_dict().items()},
        )
        print(
            gen,
            args.games * gen,
            len(data),
            steps,
            float(loss.detach()),
            time.process_time() - start,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            sum(t.numel() for t in net.parameters()),
            flush=True,
        )


if __name__ == "__main__":
    main()
