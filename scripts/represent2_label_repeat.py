"""Paired fitting-order sensitivity in the privileged label ablation."""

from pathlib import Path
import sys
from represent2_depth import lab, root
from represent2_fit import trial
from represent2_self import ledger
from represent_models import check

seeds = (307140, 307141)
types = ("top", "corrected", "set")


def prepare():
    check(root / "players.sha256")
    check(root / "labels.sha256")
    files = [root / "label-repeat.md", root / "labels.sha256"]
    for seed in seeds:
        for kind in types:
            name = f"order-{kind}-{seed}"
            cmd = (lab / "mixed.cmd").read_text().splitlines()[0].split()
            if kind != "set":
                cmd[2] = str(lab / f"label-{kind}.txt")
            cmd[5] = str(seed)
            cmd[-1] = str(lab / (name + ".diag"))
            if not Path(cmd[-1]).is_file():
                trial(name, cmd)
            files.extend(
                [Path(cmd[-1]), Path(cmd[-1] + ".initial"), lab / (name + ".cmd")]
            )
    ledger("orders", files)


if __name__ == "__main__":
    assert sys.argv[1] == "fit"
    prepare()
