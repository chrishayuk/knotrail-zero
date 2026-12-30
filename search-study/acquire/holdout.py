"""Post-freeze external qualification, independent observations and exact WDL."""

from common_acq import save, store, table, out, lab, sha
from observe import twin, chunks
from program import pick, evaluate
from offline import arms
from native import invoke, parse, modes
from streams import generate, unpack
from fetch import raw
from record import value
from compare import sym, interval
from games import replay
from rounds import state
import numpy as np
import gzip
import csv
import json
import tempfile
from pathlib import Path


def eligible():
    assert all(
        (out / f"0-{k}-{phase}-{arm}.json").is_file()
        for k in range(3)
        for phase in ("early", "six")
        for arm in arms
    )
    assert (out / "graph-growth.csv").exists()
    files = [
        p for p in out.iterdir() if p.name.startswith(("0-", "native-", "graph-growth"))
    ]
    store("frozen.json", {p.name: sha(p) for p in files})


def observations():
    seen = set()
    for k in range(3):
        for row in gzip.open(out / f"lessons-{k}.gz", "rt"):
            path = bytes.fromhex(row.split()[0])
            key = sym(*state(*replay(8, [p if p < 64 else -1 for p in path])))
            assert key not in seen
            seen.add(key)
    prior = set()
    for tag in ["uniform", "shift"] + [
        f"batch-{k}-{w}" for k in range(3) for w in range(5)
    ]:
        prior.update(sym(*p) for p in unpack(tag)[0])
    for r in csv.DictReader((twin.out / "ot-exam.csv").open()):
        p = [a if a < 64 else -1 for a in bytes.fromhex(r["path"])]
        key = sym(*state(*replay(8, p)))
        assert key not in seen
        prior.add(key)
    for p in [
        *value.previous.out.glob("practice-*.txt"),
        value.out / "paths.txt",
        value.out / "confirm.txt",
    ]:
        for row in p.read_text().splitlines():
            prior.add(
                sym(
                    *state(
                        *replay(8, [-1 if a >= 64 else a for a in bytes.fromhex(row)])
                    )
                )
            )
    assert not prior.intersection(seen)
    seen.update(prior)
    for name, n, edge, seed in [
        ("fresh", 4096, False, 748121),
        ("shift", 1024, True, 748122),
    ]:
        data = list(generate(seed, n, edge))
        boards = [r[:2] for r in data]
        keys = {sym(*p) for p in boards}
        assert len(keys) == n and not keys.intersection(seen)
        seen.update(keys)
        values = value.archive.call("inspect", raw(boards)).decode().splitlines()
        save(
            name + ".gz",
            gzip.compress(
                "".join(
                    f"{r[2]} {v.strip()}\n" for r, v in zip(data, values, strict=True)
                ).encode(),
                mtime=0,
            ),
        )
        yield name, boards, values


def matrix(boards, k):
    items = list(chunks(boards, k))
    b = {h: np.concatenate([a[h] for a in items]) for h in ("x", "f", "m")}
    b["r"] = np.concatenate([a["r"] + 256 * i for i, a in enumerate(items)])
    return b


def graph_score(b, steps, drop=None):
    bank = list(b["f"].T.astype(np.int32))
    col = {i + 1: x for i, x in enumerate(bank)}
    s = 700 * col[263]
    for node, a, c, neg, w, *_ in steps:
        col[node] = np.zeros_like(s) if node == drop else col[a] & (col[c] ^ neg)
        s = s + w * col[node]
    return s


def native_scores(k, mode, b):
    prefix = out / f"native-{k}-{mode}"
    bank = parse(prefix.with_suffix(".txt").read_text())
    with tempfile.TemporaryDirectory(dir=lab) as d:
        base = Path(d)
        db = base / "cold.sqlite"
        db.write_bytes(gzip.decompress(prefix.with_suffix(".sqlite.gz").read_bytes()))
        data = base / "inputs"
        data.write_bytes(b["f"].T.tobytes())
        invoke("predict", db, data, base / "scores")
        scores = np.fromfile(base / "scores", np.int32).reshape(13, -1)[::-1]
        if mode in ("promote", "reuse"):
            for node, *_ in bank[-1]:
                invoke("ablate", db, data, base / "trial", node)
                assert np.array_equal(
                    np.fromfile(base / "trial", np.int32),
                    graph_score(b, bank[-1], node),
                )
    for z, steps in zip(scores, bank, strict=True):
        assert np.array_equal(z, graph_score(b, steps))
    return scores, bank


def panel(tag, boards, values):
    ys = []
    for row in values:
        v = list(map(int, row.split()))
        ys.append(dict(zip(v[::2], v[1::2])))
    target = np.array([max(q.values()) for q in ys])
    hits = {}
    changes = []
    interventions = []
    traces = {}
    for k in range(3):
        b = matrix(boards, k)

        def select(score):
            moves = b["m"][pick(b["r"], score)]
            right = np.array([z[m] for z, m in zip(ys, moves, strict=True)]) == target
            return moves, right

        def record(group, i, s):
            m, z = select(s)
            hits.setdefault((group, i), []).append(z)
            traces[f"{k}-{group}-{i}"] = bytes(m.astype(np.uint8)).hex()
            return m, z

        def intervene(model, node, s, ref):
            m, z = select(s)
            original, y = ref
            interventions.append(
                [
                    tag,
                    k,
                    model,
                    node,
                    int((m != original).sum()),
                    int((y & ~z).sum()),
                    int((~y & z).sum()),
                ]
            )

        record("Direct", 0, b["x"][:, 7])
        for arm in arms:
            bank = json.loads((out / f"0-{k}-six-{arm}.json").read_text())["bank"]
            for i, p in enumerate(bank):
                ref = record(arm, i, evaluate(b, p))
            if arm == "promote":
                for node in ["products", "nested", *range(len(p["terms"]))]:
                    intervene(arm, node, evaluate(b, p, node), ref)
        for mode in modes:
            scores, native = native_scores(k, mode, b)
            for i, s in enumerate(scores):
                ref = record("graph-" + mode, i, s)
            if mode in ("promote", "reuse"):
                for t in native[-1]:
                    intervene(
                        "graph-" + mode, t[0], graph_score(b, native[-1], t[0]), ref
                    )
        for repeat in sorted(out.glob("repeat-*.json")):
            seed = json.loads(repeat.read_text())["seed"]
            for arm in ["promote", "flat", "uniform"]:
                p = json.loads((out / f"{seed}-{k}-six-{arm}.json").read_text())[
                    "bank"
                ][-1]
                record(f"{seed}-{arm}", 12, evaluate(b, p))
    save(
        tag + "-moves.gz",
        gzip.compress(json.dumps(traces, sort_keys=True).encode(), mtime=0),
    )
    history = {}
    rows = []
    for (key, t), data in hits.items():
        x = np.stack(data)
        ref = np.stack(
            hits[
                ("Direct", 0)
                if key.startswith("graph-") or key == "Direct"
                else ("promote", 0)
            ]
        )
        # Supplementary restarts only export final fresh moves. Count changes
        # from their common starting point with no intermediate recovery claim.
        prev, ever = history.get(key, (ref, ref))
        d = x.astype(int) - ref
        rows.append(
            [
                tag,
                key,
                t,
                *map(int, x.sum(1)),
                x.size,
                x.sum(),
                int((x & ~ever).sum()),
                int((x & ~prev & ever).sum()),
                int((prev & ~x).sum()),
                *interval(d.mean(0).tolist()),
            ]
        )
        history[key] = (x, x | ever)
    y = np.stack(hits["promote", 12])
    for key in ["Direct", *arms, *["graph-" + m for m in modes]]:
        x = np.stack(hits[key, 0 if key == "Direct" else 12])
        changes.append(
            [
                tag,
                key,
                int((y & ~x).sum()),
                int((x & ~y).sum()),
                *interval((y.astype(int) - x).mean(0).tolist()),
            ]
        )
    return rows, interventions, changes


if __name__ == "__main__":
    eligible()
    results = [panel(*data) for data in observations()]
    for i, (path, h) in enumerate(
        [
            (
                "endgames",
                "family arm wave h0 h1 h2 n correct first recovered lost delta low high",
            ),
            (
                "removal",
                "family history arm node changed helped_by_presence harmed_by_presence",
            ),
            (
                "contrasts",
                "family reference promote_only reference_only delta low high",
            ),
        ]
    ):
        table(path + ".csv", h, [row for result in results for row in result[i]])
