"""An evidence DAG for this experiment. Only the frozen Learn worker selects context keys."""

from origins import lab, out, g, depths, fetch, pin, training
from paired import request, row
from authority import context, decide
from pathlib import Path
import gzip
import tempfile
import time
import resource


def cpu():
    z = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + z.ru_utime + z.ru_stime


def worker(rows, info, token):
    cache = lab / (token + ".json")
    if not cache.exists():
        start = cpu()
        with tempfile.TemporaryDirectory(dir=lab) as d:
            db = Path(d) / "core"
            m = request(db, "fit", rows=rows, mode="context")
            read = request(db, "read", pin=m["pin"])
            for key in ("selected", "scores", "pin"):
                assert read[key] == m[key]
            probes = [
                row(info, dict(group="unseen", event=f"q-{i}", offer=f"grant-{i}"), i)
                for i in range(16)
            ]
            answers = request(db, "predict", pin=m["pin"], rows=probes)["events"]
            assert len(answers) == 16 and all(
                a["choice"] in (None, q["offer"]) and not a["group_overlap"]
                for a, q in zip(answers, probes)
            )
            raw = db.read_bytes()
            file = lab / (token + ".core.gz")
            tmp = file.with_suffix(".tmp")
            tmp.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
            tmp.replace(file)
            decision = [int(a["choice"] is not None) for a in answers]
            record = dict(
                model=m,
                decision=decision,
                queries=g.digest(answers),
                source=g.digest(rows),
                bytes=len(raw),
                cpu=round(cpu() - start, 6),
            )
            g.write(cache, [record, g.digest(record)])
    record, check = g.load(cache)
    assert record["source"] == g.digest(rows) and g.digest(record) == check
    return record


def groups(block, fold=None):
    return [r for j, r in enumerate(block) if fold is None or j // 2 % 2 == fold]


def teach_step(nodes, d, t, parts, run, engine):
    # Each component is a disjoint set of teaching groups and its own label-generating chain.
    ancestry = []
    rows = []
    meta = []
    for cases, ids in parts:
        exposed = set(nodes[ids[0]]["direct"]) if ids else set()
        inherited = set().union(*(nodes[j]["closure"] for j in ids))
        origins = set()
        chain = [nodes[j] for j in ids]
        for root, pairs in cases:
            for i, pair in enumerate(pairs):
                for seat, s in enumerate(pair):
                    if t >= len(s) - 1:
                        continue
                    event = f"{root}-{i}-{seat}"
                    used = decide(s[t + 1 :], chain)
                    gain = (s[t + 1 + used][1] - s[t][1]) / 2
                    rows.append((root, event, context(s[t]), gain))
                    origins.add(root)
        ancestry.append(
            dict(
                groups=[r for r, _ in cases],
                labels=ids,
                direct_overlap=sorted(origins & exposed),
                indirect_only=sorted((origins & inherited) - exposed),
            )
        )
        meta.append(sorted(origins | inherited))
    parents = [nodes[j]["scope"] for j in run]
    info = dict(
        pin=g.digest([pin, d, t, parents, ancestry, g.load(out / "pin.json")]),
        arm="grant",
        permission=f"stop-on-refusal-{d}-{t}",
        base=0,
    )
    data = [
        dict(row(info, dict(group=r, event=e, offer=e + "-yes"), i), gain=z)
        for r, e, i, z in rows
    ]
    assert len({r["event"] for r in data}) == len(data)
    support = [[0] * 5 for _ in range(16)]
    for _, _, j, delta in rows:
        support[j][int(delta * 2) + 2] += 1
    receipt = dict(
        support=support,
        d=d,
        t=t,
        origin=ancestry,
        execute=run,
        direct=sorted({r[0] for r in rows}),
        closure=sorted(set().union(*meta)),
        rows=len(rows),
        margin=sum(r[-1] for r in rows),
    )
    token = g.digest([info, receipt, g.digest(data)])
    if token not in nodes:
        fitted = (
            engine(data, info, token)
            if data
            else dict(decision=[0] * 16, model=None, cpu=0, bytes=0)
        )
        nodes[token] = dict(
            **receipt,
            **fitted,
            scope=g.digest([token, fitted["model"], fitted["decision"]]),
        )
    return token


def build(h, engine):
    blocks = [fetch(f"h{h}b{i}") for i in range(8)]
    nodes = {}
    paths = {}
    for d in depths:
        runs = {}
        for m in ("reused", "direct", "ancestral"):
            ids = []
            for t in reversed(range(d)):
                b = {"reused": 0, "direct": t % 2, "ancestral": t}[m]
                k = teach_step(nodes, d, t, [(blocks[b], ids)], ids, engine)
                ids = [k] + ids
            runs[m] = ids
        # Each shadow suffix uses only one half, never the group whose label it supplies.
        forks = [[], []]
        ids = []
        for t in reversed(range(d)):
            parts = (
                [(groups(blocks[0], i), forks[1 - i]) for i in range(2)]
                if t < d - 1
                else [(blocks[0], [])]
            )
            k = teach_step(nodes, d, t, parts, ids, engine)
            ids = [k] + ids
            if t > 0:
                for i in range(2):
                    child = teach_step(
                        nodes,
                        d,
                        t,
                        [(groups(blocks[0], i), forks[i])],
                        forks[i],
                        engine,
                    )
                    forks[i] = [child] + forks[i]
        runs["cross"] = ids
        runs["prospective"] = runs["reused"]
        if d <= 2:
            assert runs["direct"] == runs["ancestral"]
        if d == 1:
            assert len(set(tuple(v) for v in runs.values())) == 1
        for m, path in runs.items():
            for j, k in enumerate(path):
                node = nodes[k]
                assert node["execute"] == path[j + 1 :]
                for link in node["origin"]:
                    if m in ("direct", "cross", "ancestral"):
                        assert not link["direct_overlap"]
                    if m in ("ancestral", "cross"):
                        assert not link["indirect_only"]
        paths[str(d)] = runs
    return dict(history=h, paths=paths, nodes=nodes, worker=pin)


def freeze():
    return dict(
        source=g.load(out / "pin.json"),
        worker=pin,
        teaching=[g.digest(fetch(j)) for j, _, _ in training()],
        models=[g.digest(fetch(f"model{h}")) for h in range(6)],
    )


if __name__ == "__main__":
    for h in range(6):
        result = build(h, worker)
        g.write(out / f"model{h}.gz", result)
        print(h, len(result["nodes"]), flush=True)
    g.write(out / "freeze.json", freeze())
