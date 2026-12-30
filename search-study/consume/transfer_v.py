"""Independent transfer of the graph consumer to pre-existing Connect Four lessons."""

from shared_v import study, work, table, store, interval
from train import call, section
import numpy as np
import gzip
import struct
import tempfile
import hashlib
from pathlib import Path


def records(k):
    for line in gzip.open(study.parent / f"continuity/results/connect-{k}.gz", "rt"):
        d = np.fromstring(line, sep=" ")
        g, t, a = map(int, d[:3])
        if not t:
            cells = np.zeros((6, 7), np.uint8)
            heights = np.zeros(7, int)
        r = d[3:].reshape(-1, 8)
        assert r[:, 1].sum() == 511 and np.isfinite(r).all()
        q = r[r[:, 4] == 1]
        if len(q) > 1 and q[:, 1].sum() > 0:
            moves = q[:, 0].astype(int)
            key = min(cells.tobytes(), cells[:, ::-1].tobytes())
            yield (
                g,
                t,
                key,
                cells.copy(),
                heights[moves].copy(),
                moves,
                q[:, 2],
                q[:, 1].astype(int),
            )
        cells[heights[a], a] = 1
        heights[a] += 1
        cells = np.array([0, 2, 1], np.uint8)[cells]


def packed(rows):
    # Two reflected frames, replicated four times each to preserve the fixed count scale.
    n = sum(len(r[-1]) for r in rows)
    active = np.zeros((n, 8, 6), np.uint8)
    y = np.concatenate([r[4] for r in rows])
    x = np.concatenate([r[5] for r in rows])
    z = np.concatenate([r[6] for r in rows])
    labels = np.concatenate([r[7] for r in rows])
    sizes = np.array([len(r[5]) for r in rows], "u1")
    ix = np.repeat(np.arange(len(rows)), sizes)
    boards = np.stack([r[3] for r in rows])
    best = np.array([r[6].max() for r in rows])
    means = np.array([r[6].mean() for r in rows])
    # Sensor adapter only. No game tactics. The last two channels read the
    # relative strength of the frozen policy at the candidate.
    for j, (dy, dx) in enumerate(
        [(0, 1), (1, 0), (-1, 0), (-1, 1), (1, 1), (0, 2), (-2, 0), (-2, 1)]
    ):
        for sign, mask in [(1, 15), (-1, 240)]:
            a = y + dy
            b = x + sign * dx
            valid = (a >= 0) & (a < 6) & (b >= 0) & (b < 7)
            cat = np.where(valid, boards[ix, a % 6, b % 7] + 1, 0)
            active[np.arange(n), j, cat] |= mask
        active[z == best[ix], j, 4] = 255
        active[z >= means[ix], j, 5] = 255
    prior = np.rint(z * 1e6)
    assert np.all(abs(prior) < 2**30)
    return [
        active.tobytes(),
        sizes.tobytes(),
        prior.astype("<i4").tobytes(),
        labels.astype("<i4").tobytes(),
    ]


def metrics(rows, scores):
    out = {}
    i = 0
    for g, t, _, _, _, m, _, y in rows:
        s = scores[i : i + len(m)] / 1e6
        p = s.argmax()
        s -= s.max()
        ce = np.log(np.exp(s).sum()) - np.dot(s, y / y.sum())
        out.setdefault(g, []).append((int(y[p] == y.max()), ce, int(m[p]), int(t)))
        i += len(m)
    assert i == len(scores)
    return out


def transfer():
    allrows = [list(records(k)) for k in range(3)]
    block = {r[2] for sample in allrows for r in sample if r[0] < 128}
    rows = []
    log = []
    copies = []
    for k, sample in enumerate(allrows):
        seen = set(block)
        train = [r for r in sample if r[0] < 128]
        test = []
        for r in sample:
            if r[0] >= 128 and r[2] not in seen:
                test.append(r)
                seen.add(r[2])
        bound = sum(r[0] < 96 for r in train)
        assert 0 < bound < len(train)
        train_bytes = b"".join(map(section, [*packed(train), struct.pack("<I", bound)]))
        test_raw = packed(test)
        with tempfile.TemporaryDirectory(dir=work) as temp:
            db = Path(temp) / "c4"
            src = Path(temp) / "input"
            dst = Path(temp) / "pred"
            src.write_bytes(train_bytes)
            call("use-transfer", db, src)
            src.unlink()
            log.append(
                f"stream {k} {len(train)} {bound} {hashlib.sha256(train_bytes).hexdigest()}\n"
            )
            for arm in ("pairs", "promote", "sham"):
                log.append(call("use-step", db, arm, 6))
                log.append(call("use-show", db, arm))
            # Evaluation process sees only the new observations and parent scores.
            src.write_bytes(b"".join(map(section, test_raw[:3])))
            votes = {}
            for arm in ("main", "pairs", "promote", "sham"):
                call("use-predict", db, arm, src, dst)
                if arm == "main":
                    assert dst.read_bytes() == test_raw[2]
                votes[arm] = metrics(test, np.fromfile(dst, dtype="<i4"))
            for arm, v in votes.items():
                for ref in ("main", "pairs", "sham"):
                    counts = []
                    for g in sorted(v):
                        d = np.array(v[g])
                        old = np.array(votes[ref][g])
                        counts.append(
                            [
                                len(d),
                                d[:, 0].sum(),
                                d[:, 1].sum(),
                                (d[:, 2] != old[:, 2]).sum(),
                                (d[:, 0] - old[:, 0]).sum(),
                                (d[:, 1] - old[:, 1]).sum(),
                            ]
                        )
                        if ref == "main":
                            copies.append(
                                f"{k} {arm} {g} "
                                + " ".join(f"{int(t)}:{int(m)}" for _, _, m, t in d)
                                + "\n"
                            )
                    n, correct, ce, changes, delta, loss = np.array(counts).sum(0)
                    d = np.array(counts)
                    rows.append(
                        [
                            k,
                            arm,
                            ref,
                            len(v),
                            int(n),
                            int(correct),
                            correct / n,
                            ce / n,
                            int(changes),
                            delta / n,
                            loss / n,
                            *interval(d[:, 4] / d[:, 0]),
                        ]
                    )
            print("transfer", k, len(test), flush=True)
    store("c4-learning.txt", "".join(log))
    store("c4-predictions.txt", "".join(copies))
    table(
        "c4.csv",
        "stream arm ref games positions agree accuracy loss changed delta loss_delta game_delta low high",
        rows,
    )


if __name__ == "__main__":
    transfer()
