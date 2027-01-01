"""External ARENA CPU control. No net files under version control."""

from pathlib import Path
import subprocess
import sys
import struct
import time
import json
import numpy as np

sys.path.insert(0, "neural")
from external import ArenaNet, cases
from player import position, predict, search, legal
import torch

torch.set_num_interop_threads(1)
net = ArenaNet()
w = {k: t.numpy() for k, t in net.w.items()}
lab = Path("work/iii")
root = Path("search-study/iii/records/native")
root.mkdir(parents=True, exist_ok=True)
with (lab / "external.bin").open("wb") as f:

    def layer(a, b, k):
        f.write(struct.pack("<iii", len(b), a.shape[0] // max(1, k * k), k))
        f.write(np.asarray(a, "<f4").tobytes())
        f.write(np.asarray(b, "<f4").tobytes())

    def conv(name, norm):
        weight = w[name + ".weight"]
        assert weight.shape[2] == weight.shape[3] and name + ".bias" not in w
        c = len(weight)
        scale = w[norm + ".weight"] / np.sqrt(w[norm + ".running_var"] + 1e-5)
        bias = w[norm + ".bias"] - w[norm + ".running_mean"] * scale
        layer(
            weight.transpose(2, 3, 1, 0).reshape(-1, c) * scale, bias, weight.shape[2]
        )

    def linear(name, spatial=False):
        weight = w[name + ".weight"]
        if spatial:
            weight = (
                weight.reshape(len(weight), -1, 42)
                .transpose(0, 2, 1)
                .reshape(weight.shape)
            )
        layer(weight.T, w[name + ".bias"], 0)

    conv("features.0", "features.1")
    for block in ["features.3", "features.4"]:
        for i in ["1", "2"]:
            conv(block + ".conv" + i, block + ".bn" + i)
    for name in ["actor.net", "critic.net"]:
        conv(name + ".0", name + ".1")
        linear(name + ".4", True)
    linear("critic.net.6")
exe = lab / "external"
subprocess.run(
    [
        "clang++",
        "-std=c++17",
        "-O3",
        "-framework",
        "Accelerate",
        str(Path(__file__).with_name("arena.cpp")),
        "-o",
        str(exe),
    ],
    check=True,
)


def batch(lines, n):
    rows = subprocess.check_output(
        [exe], input="".join(f"{n} 0 {line}\n" for line in lines), text=True
    )
    return np.array([r.split() for r in rows.splitlines()], float)


info = {}
rows = cases()
ids = [r["moves"] for r in rows]
assert all(ids)
answers = batch(ids, 0)
states = list(map(position, ids))
ref = []
for i in range(0, len(ids), 128):
    logits, values = predict(net, states[i : i + 128])
    ref.extend(np.column_stack([values, logits]))
diff = np.abs(answers - np.array(ref))
assert diff.max() < 0.001, diff.max()
info["max_abs_logits"] = float(diff[:, 1:].max())
info["max_abs_value"] = float(diff[:, 0].max())
native = "".join(
    str(max(legal(s), key=lambda a: v[a + 1]))
    for s, v in zip(states, answers, strict=True)
)
expected = Path("results/championship2/arena-actions.txt").read_text().strip()
info["same_direct"] = sum(a == b for a, b in zip(native, expected, strict=True))
info["positions"] = len(ids)
assert info["same_direct"] >= len(ids) - 2
panel = (lab / "clock.txt").read_text().splitlines()[:96]
for n in [16, 100]:
    actual = batch(panel, n)
    clock = time.process_time()
    reference = [search(net, [position(s)], n)[0].choice() for s in panel]
    elapsed = (time.process_time() - clock) * 1e6 / len(panel)
    same = int(np.sum(actual[:, 0] == reference))
    info[str(n)] = {
        "n": len(panel),
        "same": same,
        "python_us": elapsed,
        "native_us": float(actual[:, 2].mean()),
    }
    assert same >= len(panel) - 1
print(info, flush=True)
(root / "check.json").write_text(json.dumps(info, indent=2) + "\n")
