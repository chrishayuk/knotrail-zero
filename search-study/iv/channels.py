"""Compile learned predicates, retain pre-match fits and audit outcomes."""

import json
import csv
import gzip
import subprocess
import sys
import hashlib
import numpy as np
from compare import folder, player, write, table, check, interval, roots

out = folder / "channels"
out.mkdir(exist_ok=True)
programs = json.loads((folder / "layers.json").read_text())
freeze = []
for k, p in enumerate(programs):
    lines = [str(sum(1 << a for a in p["base"]))]
    for i, key in enumerate(["first", "second"]):
        for rule in p[key]:
            row = [i]
            for dy, dx, kind in rule:
                assert kind in ("linked-same", "outside")
                row.extend([dy, dx, int(kind == "linked-same")])
            lines.append(" ".join(map(str, row)))
    write(out / f"{k}.program", ("\n".join(lines) + "\n").encode())
    if "fit" in sys.argv:
        subprocess.run([player, "lessons", str(k)], check=True)
    for name in [out / f"{k}.{ext}" for ext in ("program", "roots", "weights")] + [
        folder / str(671104 + k) / "4-1.policy"
    ]:
        freeze.append(f"{hashlib.sha256(name.read_bytes()).hexdigest()}  {name}\n")
write(out / "freeze.txt", "".join(freeze).encode())
print("Frozen", hashlib.sha256("".join(freeze).encode()).hexdigest(), flush=True)
if "fit" in sys.argv:
    sys.exit()
panels = roots(True)
for name, panel in roots().items():
    assert panels[name] == panel
repeat = "repeat" in sys.argv
batch = panels["repeat" if repeat else "channel"]
tag = "repeat-" if repeat else ""
data = np.full((3, 6 + int(repeat), len(batch), 2), -1)
for k in range(3):
    record = out / f"{tag}{k}.gz"
    if not record.exists():
        assert "run" in sys.argv
        result = subprocess.check_output(
            [player, "channel", str(k)],
            input="".join(f"{key} {start}\n" for key, start in batch.items()).encode(),
        )
        write(record, gzip.compress(result, mtime=0))
    with gzip.open(record, "rt") as f:
        for key, arm, side, z, path in csv.reader(f):
            j, a, s, v = map(int, [key, arm, side, z])
            assert path.startswith(batch[j]) and check(path, s, None) == v
            assert data[k, a, j - min(batch), s] == -1
            data[k, a, j - min(batch), s] = v
assert data.min() >= 0
scores = data.sum(axis=3) * 25
avg = scores.mean(axis=0)
table(
    f"channels/{tag}scores.csv",
    "arm score lo hi delta d_lo d_hi v_plain p_lo p_hi v_second s_lo s_hi "
    + ("v_closure c_lo c_hi " if repeat else "")
    + "history1 history2 history3",
    [
        [
            name,
            *interval(avg[i].tolist()),
            *(
                value
                for base in [0, 1, 4, 5][: 3 + int(repeat)]
                for value in interval((avg[i] - avg[base]).tolist())
            ),
            *scores[:, i].mean(axis=1),
        ]
        for i, name in enumerate(
            ["entry", "plain", "sites", "first", "second", "closure", "truncated"][
                : avg.shape[0]
            ]
        )
    ],
)
print((out / f"{tag}scores.csv").read_text())
