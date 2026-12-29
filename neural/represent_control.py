"""Isolated neural evidence control. No Zero weights or opponent evaluations."""

from pathlib import Path
import time
import sys
import numpy as np
import torch
from torch import nn
from player import planes, position, conv, Block

lab = Path("work/represent")
seeds = (306011, 306012, 306013)


class Control(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(
            conv(3, 32), nn.ReLU(), *[Block(32) for _ in range(3)], nn.Conv2d(32, 1, 1)
        )

    def forward(self, x):
        z = self.layers(x)[:, 0]
        return (z * x[:, 2]).sum(1)


def inputs(lines):
    board = planes([position(s) for s in lines])
    h = board.sum((1, 2))
    landing = h[:, None, :] == np.arange(6)[None, :, None]
    x = np.concatenate([board, landing[:, None]], axis=1)
    return torch.from_numpy(x).contiguous(memory_format=torch.channels_last)


def loss(z, weight):
    gap = (1.0 - z[:, :, None] + z[:, None, :]).relu()
    return (0.5 * gap.square() * weight).sum((1, 2)).mean()


def fit(seed):
    assert seed in seeds
    torch.manual_seed(seed)
    torch.set_num_threads(4)
    data = [r.split() for r in (lab / "examples.txt").read_text().splitlines()]
    x = inputs([s for _, s, _ in data])
    masks = np.array([list(m) for _, _, m in data])
    assert np.array_equal(masks != "X", x[:, 2].sum(1).numpy() > 0)
    pairs = torch.from_numpy((masks == "1")[:, :, None] & (masks == "0")[:, None, :])
    w = pairs / pairs.sum((1, 2), keepdim=True)
    assert torch.allclose(w.sum((1, 2)), torch.ones(len(w)))
    model = Control().to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.001)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 24, eta_min=0.00007)
    t = time.process_time()
    for epoch in range(24):
        total = 0.0
        for ids in torch.randperm(len(x)).split(512):
            opt.zero_grad()
            val = loss(
                model(x[ids].contiguous(memory_format=torch.channels_last)), w[ids]
            )
            val.backward()
            opt.step()
            total += len(ids) * val.item()
        schedule.step()
        print(seed, epoch + 1, total / len(x), time.process_time() - t, flush=True)
    arrays = {k: v.detach().numpy() for k, v in model.state_dict().items()}
    assert all(np.isfinite(a).all() for a in arrays.values())
    p = lab / f"net-{seed}.npz"
    if p.exists():
        with np.load(p, allow_pickle=False) as old:
            assert all(np.array_equal(v, old[k]) for k, v in arrays.items())
    else:
        np.savez(p, **arrays)


def load(seed):
    net = Control()
    with np.load(lab / f"net-{seed}.npz", allow_pickle=False) as data:
        net.load_state_dict({k: torch.from_numpy(v) for k, v in data.items()})
    return net.eval().to(memory_format=torch.channels_last)


if __name__ == "__main__":
    fit(int(sys.argv[1]))
