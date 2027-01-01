"""Test a revised private gate on second, independently generated populations."""

from check_facts import (
    out,
    sha,
    lab,
    sample,
    predictions,
    rules,
    reference,
    count,
    invoke,
    raw,
    sym,
    interval,
)
from common_acq import table, store
from games import replay
from pathlib import Path
import numpy as np
import json
import gzip
import tempfile


def drops(name, boards, steps):
    with tempfile.TemporaryDirectory(dir=lab) as place:
        d = Path(place)
        db = d / "saved.sqlite"
        db.write_bytes(gzip.decompress((out / (name + ".sqlite.gz")).read_bytes()))
        (d / "boards").write_bytes(raw(boards))
        invoke("facts-drop", db, d / "boards", d / "trials")
        outv = np.fromfile(d / "trials", dtype="<u8").reshape(len(steps), len(boards))
        assert np.array_equal(outv[0], np.zeros(len(boards), dtype=np.uint64))
        return outv


def inspect():
    files = json.loads((out / "review.json").read_text())
    assert len(files) == 6 and all(sha(out / name) == h for name, h in files.items())
    seen = set()
    for i in range(2):
        for path, *_ in json.loads(
            gzip.decompress((out / f"proofs-{i}.gz").read_bytes())
        ):
            b, _ = replay(8, [m if m != 64 else -1 for m in bytes.fromhex(path)])
            seen.add(
                sym(
                    *[
                        sum(1 << p for p, s in b.items() if s == color)
                        for color in [1, -1]
                    ]
                )
            )
    rows = []
    diffs = []
    interventions = []
    demo = {}
    for family in (0, 1):
        boards, truth = sample(seen, family, 758341, "challenge-")
        total = count(truth).sum()
        q = {}
        for k in range(3):
            for mode in ("persist", "review", "repeated"):
                if mode == "repeated":
                    src = rules((out / f"persist-{k}-chain.txt").read_text())
                    steps = [src[0]] + [(299 + i, *src[1][1:]) for i in range(1, 8)]
                    pred = reference(boards, steps)
                else:
                    name = f"{mode}-{k}-chain"
                    steps = rules((out / (name + ".txt")).read_text())
                    pred = predictions(k, "chain", boards, mode)
                    for i, revised in enumerate(drops(name, boards, steps)):
                        assert not (revised & ~pred[-1]).any()
                        lost = pred[-1] & ~revised
                        new = pred[i + 1] & ~pred[i]
                        interventions.append(
                            [
                                family,
                                k,
                                mode,
                                300 + i,
                                count(lost & truth).sum(),
                                count(lost & ~truth).sum(),
                                count(lost & ~new & truth).sum(),
                            ]
                        )
                    if family == 0 and k == 0:
                        j = max(
                            range(len(boards)),
                            key=lambda j: (
                                int(pred[-1, j] & ~pred[2, j] & truth[j]).bit_count(),
                                -j,
                            ),
                        )
                        demo[mode] = dict(
                            index=j,
                            black=int(boards[j][0]),
                            white=int(boards[j][1]),
                            truth=int(truth[j]),
                            history=[int(x) for x in pred[:, j]],
                            terms=steps,
                        )
                for t, p in enumerate(pred[1:], 1):
                    rows.append(
                        [
                            family,
                            k,
                            mode,
                            t,
                            total,
                            count(p & truth).sum(),
                            count(p & ~truth).sum(),
                            int(((p & ~truth) != 0).sum()),
                        ]
                    )
                q.setdefault(mode, []).append(pred[-1])
        for m in ["persist", "repeated"]:
            for outcome, mask in [("correct", truth), ("refuted", ~truth)]:
                delta = np.stack(
                    [
                        count(r & mask) - count(s & mask)
                        for r, s in zip(q["review"], q[m], strict=True)
                    ]
                ).mean(0)
                diffs.append([family, m, outcome, *interval(delta.tolist())])
    table(
        "challenge.csv", "shift fit mode wave permanent correct refuted affected", rows
    )
    table("challenge-contrasts.csv", "shift ref outcome delta lower upper", diffs)
    table(
        "surgery.csv",
        "shift fit mode disabled lost_correct removed_errors lost_downstream",
        interventions,
    )
    store("demo.json", demo)


if __name__ == "__main__":
    inspect()
