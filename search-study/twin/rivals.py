"""Third-party Othello opponents used only during assessment."""

from shared import external as lab
from functools import lru_cache
import subprocess


@lru_cache(None)
def weights():
    import torch

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    return torch.load(lab / "opponent.pt", weights_only=True, map_location="cpu")[
        "state_dict"
    ]


def neural(batch):
    import torch
    import torch.nn.functional as F

    w = weights()

    def norm(x, key):
        return F.relu(
            F.batch_norm(
                x,
                *(
                    w[key + "." + i]
                    for i in ("running_mean", "running_var", "weight", "bias")
                ),
            )
        )

    def params(k):
        return w[k + ".weight"], w[k + ".bias"]

    with torch.inference_mode():
        x = torch.tensor(
            [[side * b.get(i, 0) for i in range(64)] for b, side, _ in batch],
            dtype=torch.float32,
        ).view(-1, 1, 8, 8)
        for i in range(1, 5):
            x = norm(F.conv2d(x, *params(f"conv{i}"), padding=int(i <= 2)), f"bn{i}")
        x = x.flatten(1)
        for i in [1, 2]:
            x = norm(F.linear(x, *params(f"fc{i}")), f"fc_bn{i}")
        z = F.linear(x, *params("fc3")).numpy()
        return [
            max(ops, key=lambda a: r[a])
            for r, (_, _, ops) in zip(z, batch, strict=True)
        ]


class Edax:
    def __init__(self, level):
        self.p = subprocess.Popen(
            [
                "edax-reversi-4.6/bin/mEdax-armv8-a",
                "-gtp",
                "-n-tasks",
                "1",
                "-book-usage",
                "off",
                "-l",
                str(level),
            ],
            cwd=lab,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        assert "edax" in self.send("name").lower()

    def send(self, cmd):
        print(cmd, file=self.p.stdin, flush=True)
        while True:
            line = self.p.stdout.readline()
            assert line, cmd
            if line[0] in "=?":
                break
        assert line[0] == "=", (cmd, line)
        assert not self.p.stdout.readline().strip()
        return line[1:].strip()

    def choose(self, path):
        self.send("clear_board")
        for i, p in enumerate(path):
            if p < 64:
                self.send(f"play {'bw'[i % 2]} {chr(97 + p % 8)}{1 + p // 8}")
        move = self.send("genmove " + "bw"[len(path) % 2]).lower()
        return (int(move[1]) - 1) * 8 + ord(move[0]) - 97

    def close(self):
        self.send("quit")
        assert self.p.wait(timeout=10) == 0
