"""A changed decision need not change the result. Check the first remote example."""

import json
from base import out, store, util
from games import replay
from late import values
from portable import scores, rules
from assess import infer
from mine import layers, codebook
from transfer import coords, bit

e = json.loads((out / "example.json").read_text())
b, s = replay(8, bytes.fromhex(e["prefix"]))
assert s == 1 and e["k"] == 0 and e["key"] == "6010"
v = values(8, b, s, set(range(64)) - b.keys())
labels = {coords(1 << a, 8)[0]: v[a] for a in sorted(v)}
print(labels, flush=True)
seq = infer(b, layers(b, codebook(util.programs[0]))["links"], rules)
mask = seq[1] | bit([33])
assert 33 in b and b[33] == 1 and b[41] == -1 and mask != seq[1]
before = scores(0, 8, b, s, [49], seq[1])[0]
after = scores(0, 8, b, s, [49], mask)[0]
assert before == e["scores"]["B7"][0] and after == e["scores"]["B7"][1]
assert abs(after - before - 0.2304244 * 2 / 8) < 1e-12
store("example-values.json", json.dumps(labels, indent=1) + "\n")
