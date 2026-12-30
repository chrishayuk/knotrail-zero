"""Replay recorded X teaching only. No diagnostic or independent labels."""

import numpy as np
from lattice import out, old, source, read, put, sha, cpu, identity
from branches import design, proposal, batch, arena, muted
from splice import reopen, append

arms = ("whole", "single", "combine")
folder = out / "autonomous"
folder.mkdir(exist_ok=True)


def risk(h, models, lesson):
    data, _ = batch(
        h, models, "scores", [(a, b) for _, a, b in lesson["examples"][120:]]
    )
    costs = np.zeros(len(models))
    for line, labels in zip(data, lesson["labels"][120:], strict=True):
        z = (
            np.array(line.split()[1:], dtype=np.float64).reshape(-1, len(models))
            * 1.0e-6
        )
        y = np.array(labels[1::2])
        costs += np.logaddexp.reduce(z, axis=0) - y @ z / y.sum()
    return dict(zip(models, (costs * 1e9).round().astype(int).tolist()))


def restrict(entry, b, m):
    return append(
        entry, [v[1:4] + [v[-1]] for i, v in enumerate(b) if m & (1 << i) and v[-1]]
    )


def screening(h, entry, b, lesson):
    atoms = [1 << i for i in range(8)]
    risk0 = risk(h, {m: restrict(entry, b, m) for m in [0, *atoms]}, lesson)
    return (
        dict(
            whole=255,
            single=min(atoms, key=risk0.get),
            combine=sum(m for m in atoms if risk0[m] < risk0[0]),
        ),
        risk0,
    )


def branch(h):
    name = old / f"lesson-{h}.gz"
    assert sha(name.read_bytes()) == read(old / "input-lock.json")[name.name]
    start = source(h)["hist"][-1]["terms"]
    current = {m: start for m in arms}
    rows = []
    for j, lesson in enumerate(read(name)):
        context = design(h, j, lesson)
        offers = {}
        actions = {}
        for m in arms:
            base = current[m]
            parent = identity(base)
            if parent not in offers:
                rec, _ = proposal(h, context, base)
                block = rec["trial"]["terms"][-8:]
                assert all(t[3:5] == [-1, 0] for t in block)
                masks, r = screening(h, base, block, lesson)
                offers[parent] = dict(record=rec, masks=masks, screen=r)
            item = offers[parent]
            mask = item["masks"][m]
            alt = restrict(base, item["record"]["trial"]["terms"][-8:], mask)
            competitors = dict(entry=base, trial=alt)
            values = risk(h, competitors, lesson)
            direct = arena(h, competitors, lesson["private"])["scores"]["trial"]
            assert len(direct) == 32
            take = values["trial"] < values["entry"] and sum(direct) > 64
            if take:
                current[m] = alt
            actions[m] = dict(
                before=parent,
                mask=mask,
                risk=values,
                points=direct,
                take=take,
                terms=current[m],
                receipt=reopen(h, lesson, j, current[m]),
            )
        rows.append(dict(offers=offers, actions=actions))
    put(folder / f"learn-{h}.gz", rows)


def structure(h):
    lessons = read(old / f"lesson-{h}.gz")
    initial = source(h)["hist"][-1]["terms"]
    t = read(folder / f"learn-{h}.gz")[0]["offers"][identity(initial)]["record"][
        "trial"
    ]["terms"]
    quiet = muted(t)
    setup = design(h, 1, lessons[1])
    normal, _ = proposal(h, setup, initial)
    gate, _ = proposal(h, setup, quiet, True)
    assert normal["digest"] == gate["digest"]
    models = dict(
        base=initial,
        muted=quiet,
        plain=normal["trial"]["terms"],
        gated=gate["trial"]["terms"],
    )
    data, _ = batch(h, models, "scores", setup[-1])
    differ = []
    for line in data:
        a = np.array(line.split()[1:], dtype=int).reshape(-1, 4)
        assert (a[:, 0] == a[:, 1]).all()
        differ.append(bool(a[:, 2].argmax() != a[:, 3].argmax()))
    put(folder / f"gate-{h}.gz", dict(normal=normal, gate=gate, differ=differ))


if __name__ == "__main__":
    for h in range(12):
        t = cpu()
        if not (folder / f"learn-{h}.gz").exists():
            branch(h)
        structure(h)
        elapsed = cpu() - t
        print(h, round(elapsed, 3), flush=True)
        if not (folder / f"time-{h}.json").exists():
            put(folder / f"time-{h}.json", elapsed)
    put(
        folder / "lock.json",
        {
            f.name: sha(f.read_bytes())
            for kind in ("learn", "gate")
            for f in folder.glob(kind + "-*.gz")
        },
    )
