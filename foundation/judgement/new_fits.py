"""Second study. Reuse Ancestry's actual Learn request builder and label protocol."""

from judge_data import lab, out, g
from foundation.judgement.fit import fit
from foundation.judgement.panels import excluded, previous
import acquisition as ac

histories = range(6, 24)


def generate_roots():
    seen = excluded()
    for p in range(2):
        for r, _ in g.load(out / f"exam{p}.gz"):
            g.mark(seen, bytes.fromhex(r), True)
    for name, seed, n in [(f"teach{h}", 7741000 + h, 16) for h in histories] + [
        ("test0", 7742001, 256),
        ("test1", 7742002, 256),
    ]:
        rng = g.Random(seed)
        yield (
            name,
            [bytes(g.fresh(rng, seen, 8 + 8 * (i % 2))[0]).hex() for i in range(n)],
        )


def sample(name, roots):
    f = out / f"{name}.gz"
    items = []
    for j in range(0, len(roots), 16):
        b = lab / f"{name}-{j}.gz"
        subset = roots[j : j + 16]
        if not b.exists():
            records = [
                [r, g.query(r, range(12), binary=previous / "native/branches")]
                for r in subset
            ]
            g.write(b, [g.digest(records), records])
        crc, records = g.load(b)
        assert crc == g.digest(records) and subset == [r for r, _ in records]
        items += records
    g.write(f, items)
    return items


def stages(block, engine):
    nodes = {}
    halves = [ac.groups(block, i) for i in range(2)]
    forks = [[], []]
    ids = []
    for t in reversed(range(8)):
        parts = (
            [(halves[i], forks[1 - i]) for i in range(2)] if t < 7 else [(block, [])]
        )
        k = ac.teach_step(nodes, 8, t, parts, ids, engine)
        ids = [k] + ids
        if t:
            for i in range(2):
                f = ac.teach_step(
                    nodes, 8, t, [(halves[i], forks[i])], forks[i], engine
                )
                forks[i] = [f] + forks[i]
    for k in ids:
        for link in nodes[k]["origin"]:
            assert not link["direct_overlap"] and not link["indirect_only"]
    return dict(nodes=nodes, paths={"8": {"cross": ids}})


def freeze():
    return [
        [g.digest(g.load(out / f"{k}{h}.gz")) for k in ("teach", "suffix", "fit")]
        for h in histories
    ]


if __name__ == "__main__":
    ac.lab = lab
    batches = generate_roots()
    for h in histories:
        name, roots = next(batches)
        assert name == f"teach{h}"
        block = sample(name, roots)
        m = stages(block, ac.worker)
        g.write(out / f"suffix{h}.gz", m)
        models = {k: fit(h, k)[0] for k in ("reuse", "cross")}
        g.write(out / f"fit{h}.gz", models)
        print(h, models["cross"]["rows"], flush=True)
    g.write(out / "frozen.json", freeze())
