"""Independent roots only. Models and matches remain frozen."""

from discs import *
from train import cold

seen = excluded()


def add(ps):
    for p in ps:
        seen.add(key(replay(p)))


for run in read(R / "training.gz"):
    for ps in run["bands"] + [run["dev"]]:
        add(ps)
for k, v in read(R / "exam.gz").items():
    add(v if k != "local" else [x for sets in v for ps in sets for x in ps])
for i in range(0, 256, 32):
    add(row["root"] for row in read(R / f"role-{i}.gz"))
for h in range(6):
    for ps in read(Z / f"o-train{h}.gz").values():
        add(ps)
for name in ["guided", "o-test0", "o-test1", "o-test2"]:
    add(read(Z / (name + ".gz")))
for h in range(6):
    paths = roots(128, Random(9739000 + h), 40, 43, seen, True)
    bank = cold(h)
    models = read(Z / f"o-fit{h}.gz")["records"][1]["definition"]["value"]
    log = []
    rc = frozen(h)
    for p in paths:
        s = replay(p)
        y = label(s, lambda s: pick(s, rc))
        v = {}
        for a, d in models.items():
            assert d["rule"] == bank[a][0] == bank[a][1]
            pred = [d["bias"] + sum(z[i] * w for i, _, w in d["rule"]) for z in obs(s)]
            m = score(s, register(d["rule"]))
            chosen = moves(s).index(m)
            assert abs(pred[chosen] - max(pred)) < 1e-10
            v[a] = [pred, chosen]
        log.append([p, y, v])
    save(Z / f"o-confirm{h}.gz", log)
    print(h, flush=True)
