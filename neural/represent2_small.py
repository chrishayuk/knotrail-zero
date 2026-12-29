"""Single-threaded matched-evidence neural control, isolated from table learning."""

from pathlib import Path
import sys
import time
import numpy as np
import torch
import represent_control as prior

torch.set_num_threads(1)


def fit(index, directory=None, batch=512):
    directory = directory or Path("work/represent2") / f"block{index}"
    seed = 307080 + index
    torch.manual_seed(seed)
    examples = [
        s.split() for s in (directory / "examples.txt").read_text().splitlines()
    ]
    x = prior.inputs([s for _, s, _ in examples])
    mask = np.array([list(m) for _, _, m in examples])
    assert np.array_equal(mask != "X", x[:, 2].sum(1).numpy() > 0)
    p = torch.from_numpy((mask == "1")[:, :, None] & (mask == "0")[:, None, :])
    w = p / p.sum((1, 2), keepdim=True)
    model = prior.Control().to(memory_format=torch.channels_last)
    opt = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.001)
    adjust = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 24, eta_min=0.00007)
    t = time.process_time()
    loss = []
    for epoch in range(24):
        total = 0.0
        for ids in torch.randperm(len(x)).split(batch):
            opt.zero_grad()
            val = prior.loss(
                model(x[ids].contiguous(memory_format=torch.channels_last)), w[ids]
            )
            val.backward()
            opt.step()
            total += len(ids) * val.item()
        adjust.step()
        loss.append(total / len(x))
    arrays = {k: v.detach().numpy() for k, v in model.state_dict().items()}
    assert all(np.isfinite(v).all() for v in arrays.values())
    path = directory / f"net-{seed}.npz"
    if not path.exists():
        np.savez(path, **arrays)
    else:
        with np.load(path, allow_pickle=False) as old:
            assert all(np.array_equal(v, old[k]) for k, v in arrays.items())
    print(index, len(x), loss[0], loss[-1], time.process_time() - t, flush=True)


@torch.inference_mode()
def predict(index):
    prior.lab = Path("work/represent2") / f"block{index}"
    net = prior.load(307080 + index)
    seq = sys.stdin.read().splitlines()
    for pos in range(0, len(seq), 256):
        x = prior.inputs(seq[pos : pos + 256])
        z = net(x)
        z[x[:, 2].sum(1) == 0] = -torch.inf
        print(*z.argmax(1).tolist())


if __name__ == "__main__":
    if sys.argv[1] == "play":
        predict(int(sys.argv[2]))
    else:
        assert sys.argv[1] == "fit"
        for j in range(1, 9):
            fit(j)
