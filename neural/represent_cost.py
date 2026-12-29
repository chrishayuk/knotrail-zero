"""Single-board CPU observations outside timed matches and training."""

from statistics import median
import sys
import subprocess
import time
import torch
from represent_control import load, inputs
from represent_models import entrants, prior, check, command
from represent_data import lab, root
from represent_structure import arms, table


@torch.inference_mode()
def neural(seed, lines):
    net = load(seed)
    x = inputs(lines)

    def loop(count):
        start = time.process_time()
        for row in x[:count]:
            z = net(row[None])
            z[0, row[2].sum(0) == 0] = -torch.inf
            int(z.argmax(1).item())
        return 1e6 * (time.process_time() - start) / count

    loop(20)
    timing = [loop(len(lines)) for _ in range(3)]
    return sum(a.numel() * a.element_size() for a in net.state_dict().values()), timing


def run():
    torch.set_num_threads(1)
    check(root / "players.sha256")
    lines = [
        r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()[::19]
    ][:2048]
    data = []
    for name in entrants:
        if name in prior:
            continue
        if name in arms or name == "short":
            count = 64 if name == "short" else 256
            size = count * 1032
            p = subprocess.run(
                command(name, "cost"),
                input="\n".join(lines) + "\n",
                capture_output=True,
                check=True,
                text=True,
            )
            timing = list(map(float, p.stdout.splitlines()))
        else:
            size, timing = neural(int(name.split("-")[1]), lines)
        data.append(
            [
                name,
                size,
                len(lines),
                len(timing),
                *[round(t, 4) for t in (median(timing), min(timing), max(timing))],
            ]
        )
    if "record" in sys.argv:
        table(
            "cost",
            "name payload_bytes positions passes median_us minimum_us maximum_us",
            data,
        )
    else:
        for row in data:
            print(*row)


if __name__ == "__main__":
    run()
