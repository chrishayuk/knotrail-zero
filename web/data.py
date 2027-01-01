"""Everything the site needs besides the program, from the frozen archive.

python3 web/data.py HISTORY_DIR OUT     (HISTORY_DIR is written by examples/history.rs)
Only copies, folds and selects. It trains nothing and measures nothing.
"""

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SIZES = {"XS": (32, 2), "S": (64, 4)}


def network(name, out):
    """neural/NAME.npz with its batch normalisation folded in, channels last."""
    p = np.load(ROOT / f"neural/{name}.npz", allow_pickle=False)
    c, n = SIZES[name]
    parts = []

    def conv(at):
        scale = p[at + ".1.weight"] / np.sqrt(p[at + ".1.running_var"] + 1e-5)
        w = p[at + ".0.weight"] * scale[:, None, None, None]
        parts.append(w.transpose(2, 3, 1, 0))
        parts.append(p[at + ".1.bias"] - p[at + ".1.running_mean"] * scale)

    def dense(at):
        parts.extend([p[at + ".weight"], p[at + ".bias"]])

    conv("body.0")
    for i in range(n):
        conv(f"body.{i + 2}.layers.0")
        conv(f"body.{i + 2}.layers.2")
    conv("policy.0")
    conv("value.0")
    dense("policy.3")
    dense("value.3")
    dense("value.5")
    data = np.array([c, n], "<u4").tobytes()
    data += b"".join(x.astype("<f4").tobytes() for x in parts)
    (out / f"{name}.net").write_bytes(data)


def fixture(name, lines):
    """What the original network says, for the test of the Rust copy."""
    sys.path.insert(0, str(ROOT / "neural"))
    import player

    net = player.load(name, ROOT / f"neural/{name}.npz")
    rows = []
    for line in lines:
        s = player.position(line)
        logits, value = player.predict(net, [s])
        choices = [player.search(net, [s], n)[0].choice() for n in (1, 16, 60)]
        visits = player.search(net, [s], 60)[0].visits()
        rows.append(dict(line=line, logits=logits[0].tolist(), value=value[0], choices=choices, visits=visits))
    return rows


def removals():
    """Where switching off computation 176 changed whether a win is guaranteed."""
    rows = []
    for line in (ROOT / "results/route/term.txt").read_text().splitlines()[1:]:
        group, mine, theirs, on, off, *_ = line.split()
        rows.append(dict(group=int(group), at=f"@{mine},{theirs}", on=on, off=off))
    return rows


def handoffs():
    page = (ROOT / "results/capability/case.html").read_text()
    cases = json.JSONDecoder().raw_decode(page, page.index("=[[{") + 1)[0][0]
    out = []
    for c in cases:
        b = [0, 0]
        for i, v in enumerate(c["root"]):
            if v != 1:
                b[v == 4] |= 1 << (i // 7 * 8 + i % 7)
        seed = int(re.search(r"Seed (\d+)", c["label"])[1])
        out.append(dict(label=c["label"], seed=seed, split=c["split"], at=f"@{b[0]},{b[1]}"))
    return out


def main():
    history, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name in SIZES:
        network(name, out)
    champions = ROOT / "results/championship"
    for name in ("direct", "guided", "champion"):
        shutil.copy(champions / f"{name}.model", out / f"{name}.model")
    joint = (ROOT / "results/route/players/101-100-joint.zero").read_text()
    (out / "studied.model").write_text("bias 0.0\n" + joint.split("\n", 1)[1])
    cases = handoffs()
    for seed in sorted({c["seed"] for c in cases}):
        shutil.copy(ROOT / f"results/route/players/{seed}-500-full.zero", out / f"pair-{seed}.zero")
    (out / "cases.json").write_text(json.dumps(dict(removals=removals(), handoffs=cases), indent=1))
    lines = ["", "3", "33", "3324", "550136", "0123456", "332211", "443526610"]
    fixtures = {n: fixture(n, lines) for n in SIZES}
    (ROOT / "web/tests/network.json").write_text(json.dumps(fixtures, indent=1))


main()
