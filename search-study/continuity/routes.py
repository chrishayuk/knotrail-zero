"""Post-hoc paired analysis. Cross-score the fresh paths of both compared arms."""

import numpy as np
from common import out, read, run, table
from learn import Context, Model
from tournament import position, decode
from diagnose import states
from games import initial, capture


def inspect(batch, k):
    panel = {}
    for line in read(out / f"{batch}-{k}.gz"):
        j, a, s, z, path, *_ = line.split()
        panel[int(j), int(s), int(a)] = path
    return replay_inputs(panel, k, f"{batch}-wdl-{k}.gz", {1, 4})


def replay_inputs(panel, k, file, include):
    late = {key: states(path, key[1]) for key, path in panel.items()}
    boards = sorted(
        {(x, y) for r, _ in late.values() for t, us, x, y, ms, a in r if len(ms) > 1}
    )
    labels = {}
    for key, line in zip(boards, read(out / file), strict=True):
        packed = list(map(int, line.split()))
        labels[key] = dict(zip(packed[::2], packed[1::2]))
    queries = []
    rows = []
    for (j, seat, arm), path in panel.items():
        if arm not in include:
            continue
        r, v = late[j, seat, arm]
        values = {}
        for t, us, x, y, ms, a in reversed(r):
            q = labels[x, y] if len(ms) > 1 else {a: -v}
            v = max(q.values())
            if us:
                values[t] = (q[a], q)
        b = initial(8)
        for t, a in enumerate(bytes.fromhex(path)):
            s = (-1) ** t
            if t >= 16 and t % 2 == seat:
                eligible = t - 2 in values and values[t - 2][0] == 1
                rows.append(
                    (
                        j,
                        seat,
                        arm,
                        t,
                        a,
                        len(b) / 64,
                        values[t][1] if eligible else None,
                    )
                )
                queries.append(position(b, s))
            if a != 64:
                inv = capture(b, 8, a, s)
                assert inv
                b.update(dict.fromkeys([a, *inv], s))
    results = run("engine", k, ("\n".join(queries) + "\n").encode()).splitlines()
    return zip(rows, results, strict=True)


def inspect_panel(batch, k):
    model = Model(f"fit-{k}")
    for (j, seat, arm, t, a, f, wdl), line in inspect(batch, k):
        if t < 18 or a == 64:
            mem = Context()
        if a == 64:
            if wdl is not None:
                yield [k, j, seat, arm, t, 0, 0, 0]
            continue
        ms, z = decode(line)
        pred, frame, gate = model.decide(mem, ms, z, f)
        assert a in ms[pred[arm] == pred[arm].max()]
        if wdl is not None:
            bad = np.array([wdl[m] < 1 for m in ms])
            yield [
                k,
                j,
                seat,
                arm,
                t,
                int(wdl[a] < 1),
                *[bad[pred[i] == pred[i].max()].mean() for i in [1, 4]],
            ]
        mem.advance(a, frame)


def main():
    results = []
    for batch in ["matches", "strong"]:
        rows = [row for k in range(3) for row in inspect_panel(batch, k)]
        table(
            batch + "-routes.csv",
            "history opening seat arm ply actual board gated",
            rows,
        )
        x = np.array(rows)
        for arm in [1, 4]:
            part = x[x[:, 3] == arm]
            delta = part[:, 7] - part[:, 6]
            results.append(
                [
                    batch,
                    arm,
                    len(part),
                    *part[:, 5:].sum(0),
                    np.maximum(0, -delta).sum(),
                    np.maximum(0, delta).sum(),
                ]
            )
    table(
        "routes.csv", "batch arm opportunities actual board gated fixed hurt", results
    )
    print(results)


if __name__ == "__main__":
    main()
