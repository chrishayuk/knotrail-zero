"""Local inference adapter for ARENA's published Connect4Model. No remote code."""

from hashlib import sha256
import json
from pathlib import Path
import torch
from torch.nn import functional as F
from player import position, search

LAB = Path("work/crossover")


def checked(name, digest, base=LAB):
    src = base / name
    if sha256(src.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected data in {src}")
    return src


def cases():
    p = checked(
        "pons.json", "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    return json.loads(p.read_text())["positions"]


class ArenaNet:
    def __init__(self, base=LAB):
        weights = checked(
            "arena.pt",
            "d323100d3a6edfc4de331fd294b04b25fb733a3489740f21484ec52ba7b6141e",
            base,
        )
        self.w = torch.load(weights, weights_only=True, map_location="cpu")
        assert (
            sum(
                t.numel()
                for name, t in self.w.items()
                if name.endswith((".weight", ".bias"))
            )
            == 612622
        )

    def __call__(self, x):
        w = self.w

        def conv(x, k):
            a = w[k + ".weight"]
            return F.conv2d(x, a, padding=a.shape[-1] // 2)

        def norm(x, k):
            return F.batch_norm(
                x,
                *(
                    w[k + "." + suffix]
                    for suffix in ["running_mean", "running_var", "weight", "bias"]
                ),
            )

        def linear(x, k):
            return F.linear(x, w[k + ".weight"], w[k + ".bias"])

        def head(x, k):
            z = norm(conv(x, k + ".0"), k + ".1").relu()
            return linear(z.flatten(1), k + ".4")

        # ARENA uses top row first and channels [empty, mover, opponent].
        x = torch.cat([1 - x.sum(dim=1, keepdim=True), x], dim=1).flip(2)
        x = norm(conv(x, "features.0"), "features.1").relu()
        for k in ("features.3", "features.4"):
            h = norm(conv(x, k + ".conv1"), k + ".bn1").relu()
            x = (x + norm(conv(h, k + ".conv2"), k + ".bn2")).relu()
        v = linear(head(x, "critic.net").relu(), "critic.net.6").tanh()
        return head(x, "actor.net"), v.flatten()


def direct(net, lines):
    return [
        r.choice()
        for start in range(0, len(lines), 128)
        for r in search(net, [position(s) for s in lines[start : start + 128]], 0)
    ]


def measure(choices, rows):
    right = 0
    for row, a in zip(rows, choices, strict=True):
        scores = row["scores"]
        assert scores[a] != -1000
        right += scores[a] > 0 if max(scores) > 0 else scores[a] == 0
    return right


if __name__ == "__main__":
    rows = cases()
    moves = direct(ArenaNet(), [r["moves"] for r in rows])
    n = measure(moves, rows)
    print(n, len(rows), n / len(rows))
    assert len(rows) == 6705 and round(n / len(rows), 3) == 0.899
    (LAB / "ARENA.moves").write_text("".join(map(str, moves)) + "\n")
