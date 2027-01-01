"""Final matched-marginal control, without training."""

from lab import out, work, g, load, gains, offers
from foundation.observe.replicate import generate
from foundation.observe.qualify import top
from foundation.observe.challenge import split
import numpy as np
import subprocess
import hashlib
import shutil
import sys


def build():
    src = work / "partition"
    target = work / "cross"
    target.mkdir(exist_ok=True)
    for name, digest in g.load(out / "native.json").items():
        if name == "main.rs":
            digest = g.load(out / "confirm.json")["source"]
        assert hashlib.sha256((src / name).read_bytes()).hexdigest() == digest
        shutil.copyfile(src / name, target / name)
    p = target / "main.rs"
    s = p.read_text()
    for a, b in [
        (
            "if tape>8 { 40+seat as u64*16+tape } else { seat as u64 *16+tape }",
            "seat as u64 * 16 + if tape==0 {0} else {1 + (tape-1)%4 + 4*((tape-1)/8)}",
        ),
        ("if tape>8 && !divided", "if tape>0 && !divided"),
        ("if tape < 13", "if (tape-1)%8 < 4"),
    ]:
        assert s.count(a) == 1
        s = s.replace(a, b)
    p.write_text(s)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "tapes",
        ],
        cwd=target,
        check=True,
    )
    pin = hashlib.sha256(p.read_bytes()).hexdigest()
    g.write(out / "cross-pin.json", dict(source=pin))
    generate(pin, "cross", "cross")


def eligible(z):
    # For each action check disjointness across *both* phases.
    for arm in (0, 1):
        for x, y in ((2, 10), (2, 26), (18, 10), (18, 26)):
            pair = z[:5] + [z[5][:18] + z[5][x : x + 8] + z[5][y : y + 8]]
            if not split(pair, arm):
                return False
    return True


def assess():
    panel = load("cross", 0) + load("cross", 1)
    events = list(offers(panel))
    rows = [(j, z) for j, s, z in events if eligible(z)]
    effects = []
    for b in range(32):
        a = (
            np.array([gains(z)[1:] for j, z in rows if j // 16 == b])
            .reshape(-1, 4, 4)
            .mean(2)
        )
        k = (len(a) + 2) // 4
        rank = np.array([top(v, k) - k / len(a) for v in a[:, :2].T])
        matrix = 100 * (rank @ a[:, 2:]) / 32
        effects.append(matrix)

    def summary(x):
        m = x.mean()
        d = x.std(ddof=1) * 2.039513 / np.sqrt(32)
        return dict(
            interval=[float(m), float(m - d), float(m + d)],
            panels=x.reshape(2, 16).mean(1).tolist(),
        )

    a, b, c, d = np.array(effects).reshape(32, 4).T
    same = (a + d) / 2
    other = (b + c) / 2
    r = dict(
        offers=len(events),
        eligible=len(rows),
        same=summary(same),
        other=summary(other),
        difference=summary(same - other),
        blocks=np.array(effects).tolist(),
    )
    g.write(out / "cross.json", r)
    print({k: v for k, v in r.items() if k != "blocks"})


if __name__ == "__main__":
    if "--run" in sys.argv:
        build()
    assess()
