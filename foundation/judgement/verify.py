"""Independent scalar ranking, terminal replay and common continuation checks."""

from judge_data import out, g, source, rows, training, arms, np, fetch
from foundation.judgement.evaluate import run, summary
from foundation.judgement.fit import fit
from foundation.judgement.panels import starts
from foundation.permissions.verify import audit
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import mean


def independent(s, h):
    suffix = source(h)[0]
    j = 1
    while j < len(s) - 1 and j < 8:
        n, gap, vote, dist = s[j][3:7]
        key = int(f"{int(dist <= 250000)}{vote}{int(gap <= 100000)}{int(n <= 28)}", 2)
        if not suffix[j - 1]["decision"][key]:
            break
        j += 1
    return j


def scalar(panel, h, expected):
    weights = g.load(out / f"fit{h}.gz")["cross"]["heads"]["rank"]
    names = ["random", "confidence", "cross/rank", "oracle"]
    values = {m: [0.0] * 6 for m in names}
    buckets = [[] for _ in range(12)]
    for _, _, i, _, x, s in rows(panel):
        pred = round(sum(a * b[0] for a, b in zip(x + [1], weights)), 10)
        z = s[independent(s, h)][1]
        a = s[0][1]
        y = (z - a) / 2
        buckets[i].append(
            (
                [0, -s[0][4], pred, y],
                [1, y, y > 0, y < 0, a == 1 and z != 1, a != 1 and z == 1],
            )
        )
    for bucket in buckets:
        k = (len(bucket) + 2) // 4
        if not k:
            continue
        for j, name in enumerate(names):
            ordered = sorted(bucket, key=lambda p: p[0][j], reverse=True)
            cut = ordered[k - 1][0][j]
            left = sum(p[j] > cut for p, _ in ordered)
            tie = sum(p[j] == cut for p, _ in ordered)
            for p, z in ordered:
                f = 1 if p[j] > cut else (k - left) / tie if p[j] == cut else 0
                for a, v in enumerate(z):
                    values[name][a] += f * v
    for name, v in values.items():
        assert np.allclose(
            v, [expected[name][i] for i in (1, 10, 4, 5, 7, 8)], rtol=0, atol=1e-8
        ), (name, v, expected[name])


def verify(online):
    data = g.load(out / "receipts.gz")
    assert data == run() and summary(data) == g.load(out / "report.json")
    panel = g.load(out / "exam0.gz") + g.load(out / "exam1.gz")
    if online:
        assert [r for _, rs in starts() for r in rs] == [r for r, _ in panel]
    from world import key, replay

    seen = set()
    for name in (
        [f"h{h}b{i}" for h in range(6) for i in range(8)]
        + [f"q{h}" for h in range(6)]
        + ["x0", "x1", None]
    ):
        for root, _ in fetch(name) if name else panel:
            ident = key("o", replay("o", bytes.fromhex(root)))
            assert ident not in seen
            seen.add(ident)
    n, paths = audit(panel)
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "audit"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", "foundation/cup/audit.rs", "-o", exe],
            check=True,
        )
        checked = subprocess.check_output(
            [exe], input="".join("o " + p + "\n" for p in paths), text=True
        )
        assert list(map(int, checked.split())) == list(paths.values())
    print("terminal replay", n, len(paths), flush=True)
    for h in range(6):
        for k in range(32):
            scalar(panel[16 * k : 16 * k + 16], h, data["grid"][h][k]["full-25"])
        models = g.load(out / f"fit{h}.gz")
        for arm in arms:
            model = models[arm]
            records = training(h, arm)
            assert model["data"] == g.digest(records)
            if online:
                assert fit(h, arm)[0] == model
            for cell, estimate in enumerate(model["learn"]["values"]):
                means = []
                for keys in model["learn"]["fit"]["selected"]:
                    gains = [
                        r[4]
                        for r in records
                        if all(r[3][j] == (cell >> j) & 1 for j in keys)
                    ]
                    if gains:
                        means.append(mean(gains))
                assert abs(mean(means or [0]) - estimate) < 1e-9
        print("verified", h, flush=True)
    g.write(
        out / "checks.json",
        dict(
            roots=len(panel), records=n, terminal=len(paths), batches=192, estimates=384
        ),
    )


if __name__ == "__main__":
    verify("--offline" not in sys.argv)
