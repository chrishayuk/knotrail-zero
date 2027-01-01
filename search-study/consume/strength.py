"""Additional agent. Re-score VALUE's ordered pair without accessing successors."""

from shared_v import work, res, prev, store, table, digest
from matches import policy
from queries import Address, pairs, from_batch
from judge import model, payload
from train import call, section, parameters, arms
from fast import export, names, call as engine
import json
import gzip
import tempfile
import struct
from pathlib import Path
import numpy as np


def pair(k, xy):
    b = Address(k, xy)
    ab = pairs(b)
    q = from_batch(b)
    cfg = model("mixed", k)
    swap = payload(q, cfg, 0) > cfg["packs"][0]["cut"]
    m = b.moves[ab].copy()
    m[swap] = m[swap, ::-1]
    gap = np.rint(np.abs(b.base[ab[:, 0]] - b.base[ab[:, 1]]) * 1e6)
    assert np.isfinite(gap).all() and gap.max() < 1e8
    gap = np.maximum(gap, 1).astype(int)
    return list(zip(m, gap))


def pack(xy, votes):
    board = np.array(xy, "<u8").T
    m, gap = zip(*votes)
    z = np.column_stack((gap, np.zeros(len(gap), int))).astype("<i4")
    return b"".join(
        map(
            section,
            [
                board[0].tobytes(),
                board[1].tobytes(),
                np.array(m, "u1").tobytes(),
                bytes([2]) * len(votes),
                z.tobytes(),
            ],
        )
    )


def evidence(k):
    cases = sorted(
        [
            list(map(int, line.split()))
            for line in gzip.open(res / f"more-{k}.gz", "rt")
            if len(line.split()) >= 8
        ],
        key=lambda r: r[0],
    )
    xy = [tuple(r[2:4]) for r in cases]
    votes = []
    for i in range(0, len(xy), 384):
        votes.extend(pair(k, xy[i : i + 384]))
    count = []
    covered = []
    agreement = []
    for r, (choices, gap) in zip(cases, votes, strict=True):
        y = dict(zip(r[4::2], r[5::2], strict=True))
        counts = [y[a] for a in choices]
        assert len(set(choices)) == 2 and sum(y.values()) == 1023
        count.append(counts)
        covered.append(int(max(counts) == max(y.values())))
        agreement.append(int(counts[0] == max(y.values())))
    valid = [i for i, v in enumerate(count) if sum(v) > 0]
    selected = pack([xy[i] for i in valid], [votes[i] for i in valid])
    bound = sum(cases[i][0] < 192 for i in valid)
    stats = [k, len(xy), len(valid), bound, sum(covered), sum(agreement)]
    return selected + section(np.array(count, "<i4")[valid].tobytes()) + section(
        parameters()
    ) + section(struct.pack("<I", bound)), stats


def install(k):
    target = work / f"strong-{k}.sqlite"
    f = res / f"strong-{k}.json"
    if f.exists() and target.exists():
        return
    data, stats = evidence(k)
    print("strong fit", stats, flush=True)
    text = ""
    terms = {}
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        p = Path(tmp) / "base"
        p.write_bytes(
            gzip.decompress((prev / f"review-{k}-chain.sqlite.gz").read_bytes())
        )
        src = Path(tmp) / "evidence"
        src.write_bytes(data)
        call("use-init", p, src)
        src.unlink()
        for arm in arms:
            text += call("use-step", p, arm, 6)
            raw = call("use-show", p, arm)
            terms[arm] = [list(map(int, line.split())) for line in raw.splitlines()]
            print(k, arm, len(terms[arm]), flush=True)
        store(f.name, json.dumps(terms, sort_keys=True) + "\n")
        store(f"strong-{k}.txt", text)
        store(f"eligible-{k}.txt", " ".join(map(str, stats)) + "\n")
        p.replace(target)


def setup(k):
    export(k, json.loads((res / f"strong-{k}.json").read_text()), "strong")


def decide(k, xy, validate=False):
    pp = pair(k, xy)
    if validate:
        assert np.array_equal(policy(xy, k)[0], [m[0] for m, g in pp])
    x = engine(k, "details", xy, "strong")
    scores = []
    for data, (moves, gap), (a, b) in zip(x, pp, xy, strict=True):
        from matches import options

        board = {i: 1 if a >> i & 1 else -1 for i in range(64) if (a | b) >> i & 1}
        legal = sorted(options(board, 1))
        ix = [legal.index(c) + 1 for c in moves]
        z = (
            np.array(list(map(int, data.split())), dtype=object)
            .reshape(len(names), -1)[:, ix]
            .astype(np.int64)
        )
        scores.append(z - z[:1] + np.array([gap, 0]))
    scores = np.stack(scores)
    if validate:
        with tempfile.TemporaryDirectory(dir=work) as d:
            src, dst = Path(d) / "src", Path(d) / "dst"
            src.write_bytes(pack(xy, pp))
            for j, name in enumerate(arms, 1):
                call("use-test", work / f"strong-{k}.sqlite", name, src, dst, "full")
                raw = np.fromfile(dst, "<i4", 2 * len(xy)).reshape(len(xy), 2)
                assert np.array_equal(raw, scores[:, j]), (
                    name,
                    np.max(abs(raw - scores[:, j])),
                )
    return np.stack([z[0] for z in pp])[np.arange(len(pp))[:, None], scores.argmax(2)]


if __name__ == "__main__":
    audit = []
    pins = {}
    for k in range(3):
        install(k)
        setup(k)
        xy = [
            tuple(map(int, line.split()[2:4]))
            for line in gzip.open(res / f"more-{k}.gz", "rt")
            if len(line.split()) >= 8
        ][::51]
        out = decide(k, xy, True)
        audit.append([k, len(xy), len(xy) * 2 * len(arms)])
        for ext in ("json", "txt"):
            f = res / f"strong-{k}.{ext}"
            pins[f.name] = digest(f)
    table("strong-check.csv", "stream boards scores", audit)
    store("strong-lock.json", json.dumps(pins, sort_keys=True) + "\n")
