"""Secondary, offline transfer of the algorithm, independently refit for C4."""

import gzip
import subprocess
import sys
from pathlib import Path
import numpy as np
from common import out, root, store, lab, table, read
from learn import train, Context, Model
from compare import interval


def records(k):
    for row in read(out / f"connect-{k}.gz"):
        data = np.fromstring(row, sep=" ")
        game, t, a = map(int, data[:3])
        raw = data[3:].reshape(-1, 8)
        m = raw[:, 0].astype(int)
        assert a in m and raw[:, 1].sum() == 511 and np.isfinite(raw).all()
        yield game, t, m, raw[:, 2:], t / 42, raw[:, 1] / 511, a


def main():
    if "run" in sys.argv:
        d = Path("championship2/target/release/deps")
        (kr,) = d.glob("libknotrail_zero-*.rlib")
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                "-C",
                "codegen-units=1",
                root / "extras/connect.rs",
                "-L",
                d,
                "--extern",
                f"knotrail_zero={kr}",
                "--extern",
                f"zero_iii={d}/libzero_iii.rlib",
                "-o",
                lab / "connect",
            ],
            check=True,
        )
    rows = []
    for k in range(3):
        file = f"connect-{k}.gz"
        if not (out / file).exists():
            assert "run" in sys.argv
            store(
                file,
                gzip.compress(
                    subprocess.check_output([lab / "connect", str(677801 + k)]), mtime=0
                ),
            )
        train((r for r in records(k) if r[0] < 128), f"c4-{k}")
        model = Model(f"c4-{k}")
        scores = {g: [] for g in range(128, 192)}
        for g, t, m, z, f, y, a in records(k):
            if g < 128:
                continue
            if not t:
                mem = [Context(), Context()]
            ctx = mem[t % 2]
            pred, frame, gate = model.decide(ctx, m, z, f)
            if len(m) > 1:

                def stats(v):
                    q = v - max(v)
                    return [
                        float(np.log(np.exp(q).sum()) - y @ q),
                        100 * float((y[v == max(v)] == max(y)).mean()),
                    ]

                scores[g].append([*stats(pred[1]), *stats(pred[4])])
            ctx.advance(a, frame)
        for g, values in scores.items():
            rows.append([k, g, *np.mean(values, axis=0)])
    x = np.array(rows)
    table(
        "transfer.csv",
        "k game static_loss static_agreement gated_loss gated_agreement",
        rows,
    )
    table(
        "transfer_summary.csv",
        "scope static_loss static_agreement gated_loss gated_agreement change lo hi",
        [
            [key, *r[:, 2:].mean(0), *interval((r[:, 5] - r[:, 3]).tolist())]
            for key, r in [(i, x[x[:, 0] == i]) for i in range(3)] + [("pooled", x)]
        ],
    )


if __name__ == "__main__":
    main()
