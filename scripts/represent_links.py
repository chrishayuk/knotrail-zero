"""Exploratory intervention. Read each learned symbol as neutral in turn."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import subprocess
import json

import numpy as np
from scipy.stats import spearmanr
from represent_data import root, lab
from represent_structure import rows, counts, hub, table
from represent_models import command, check
from privileged_data import lab as old


def fit():
    records = [r.split() for r in (lab / "examples.txt").read_text().splitlines()[::2]]
    return [s for _, s, _ in records], np.array([list(m) for _, _, m in records]) == "1"


def exam():
    streams = []
    for p in ["holdout", "public", "represent-arena"]:
        if p == "public":
            raw = json.loads(Path("work/crossover/pons.json").read_text())["positions"]
            values = np.sign(np.array([r["scores"] for r in raw]))
            legal = np.array([r["scores"] for r in raw]) != -1000
            lines = [r["moves"] for r in raw]
        else:
            data = dict(r.split() for r in (old / f"{p}.txt").read_text().splitlines())
            lines = list(data)
            values = np.array([["XLDW".index(c) for c in v] for v in data.values()])
            legal = values > 0
        best = values.max(1, keepdims=True)
        use = ((values < best) & legal).any(1)
        streams.append(
            (
                [s for s, u in zip(lines, use, strict=True) if u],
                ((values == best) & legal)[use],
            )
        )
    return streams


def study(samples, title):
    seq = [s for lines, _ in samples for s in lines]
    text = "\n".join(seq) + "\n"
    y = np.vstack([y for _, y in samples])
    ix = np.arange(len(y))
    freqs = counts(rows("recursive", 1024))

    def predict(cut):
        cmd = command("recursive")
        cmd[-1] = str(cut)
        p = subprocess.run(cmd, input=text, text=True, capture_output=True, check=True)
        a = np.fromstring(p.stdout, dtype=int, sep=" ")
        assert len(a) == len(ix)
        return a

    original = predict("original")
    correct = y[ix, original]

    def count(cut):
        a = predict(cut) if cut in freqs else original
        after = y[ix, a]
        result = [cut]
        start = 0
        for lines, _ in samples:
            sl = slice(start, start + len(lines))
            changed = int(np.sum(a[sl] != original[sl]))
            helped = int((correct[sl] & ~after[sl]).sum())
            hurt = int((~correct[sl] & after[sl]).sum())
            result.extend([changed, helped, hurt, helped - hurt])
            start += len(lines)
        return result

    names = "training" if title == "fit" else "held public fresh"
    columns = "id " + " ".join(
        f"{name}_{metric}"
        for name in names.split()
        for metric in ("changed", "helped", "hurt", "net")
    )
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(count, range(256)))
    table("links-" + title, columns, results)
    print(title, len(seq), "hub", results[hub(rows("recursive", 1024))])
    if title == "exam":
        fit_data = np.loadtxt(
            root / "links-fit.csv", delimiter=",", skiprows=1, dtype=int
        )
        use = np.array(sorted(freqs))
        training = fit_data[use, -1]
        read = np.array([freqs[i] for i in use])
        stats = []
        for group, values in zip(
            names.split(), np.array(results)[use, 4::4].T, strict=True
        ):
            for subset, mask in [
                ("all", np.ones(len(use), bool)),
                ("exclude_first_16", use >= 16),
            ]:
                x = training[mask]
                y = values[mask]
                stats.append(
                    [
                        group,
                        subset,
                        len(x),
                        int((x > 0).sum()),
                        int((y > 0).sum()),
                        int(((x > 0) & (y > 0)).sum()),
                        int(((x > 0) & (y < 0)).sum()),
                        round(spearmanr(x, y).statistic, 4),
                        round(spearmanr(read[mask], y).statistic, 4),
                    ]
                )
        table(
            "link-transfer",
            "panel subset n positive_fit positive_test both_positive pos_neg rho_fit_test rho_readers_test",
            stats,
        )


if __name__ == "__main__":
    check(root / "tables.sha256")
    if sys.argv[1] == "fit":
        study([fit()], "fit")
    else:
        check(root / "players.sha256")
        check(root / "arena.sha256")
        study(exam(), "exam")
