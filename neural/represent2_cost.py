"""Compare CPU costs on identical preselected training boards, after freeze."""

from pathlib import Path
from statistics import median
import subprocess
import time
import torch
from represent2_exam import config, agent
from represent2_freeze import neural
from represent2_mine import exe
from represent2_scores import table
from represent2_depth import lab
from represent_models import command
from represent_control import inputs


@torch.inference_mode()
def control(p, lines, reflect):
    x = inputs(lines)

    def run(z):
        scores = p.net(z)
        if reflect:
            scores = (scores + p.net(z.flip(-1)).flip(-1)) * 0.5
        scores[z[:, 2].sum(1) == 0] = -torch.inf
        return int(scores.argmax(1)[0])

    for obs in x[:32]:
        run(obs[None])
    results = []
    for _ in range(5):
        start = time.process_time()
        for obs in x:
            run(obs[None])
        results.append(1.0e6 * (time.process_time() - start) / len(x))
    return sum(
        v.numel() * v.element_size() for v in p.net.state_dict().values()
    ), results


def times(cmd, lines):
    values = subprocess.check_output(cmd, text=True, input="\n".join(lines) + "\n")
    return list(map(float, values.split()))


def run():
    cfg = config()
    lines = [
        r.split()[1] for r in (lab / "examples.txt").read_text().splitlines()[::29]
    ][:2048]
    rows = []
    for name in cfg["panels"]:
        if name in (neural, "net-reflection"):
            p = agent(cfg, name)
            size, values = control(p, lines, name == "net-reflection")
            p.close()
            kind = "torch-prepared"
        elif name.startswith("refit-"):
            # No downstream readers in local/whole. Only refitted scores and refs needed.
            size = 1032 * 256
            values = times(command(name, "cost"), lines)
            kind = "rust"
        elif name in cfg["spec"]:
            spec = cfg["spec"][name]
            size = sum(Path(f).stat().st_size for f in spec[::2])
            values = times([exe, "cost", *spec], lines)
            kind = "rust"
        else:
            p = agent(cfg, name)
            values = []
            for _ in range(5):
                start = p.cpu
                p.choices(lines, range(len(lines)))
                values.append((p.cpu - start) / len(lines))
            p.close()
            size = (
                (
                    Path("results/championship/direct.model")
                    if name == "frozen-direct"
                    else Path("work/privileged") / (name + ".diagnostic")
                )
                .stat()
                .st_size
            )
            kind = "rust-text"
        assert len(values) == 5 and min(values) > 0
        rows.append(
            [name, kind, size, len(lines), median(values), min(values), max(values)]
        )
        print(name, size, round(median(values), 2), flush=True)
    table("cost", "model type bytes boards median_cpu_us min_us max_us", rows)


if __name__ == "__main__":
    run()
