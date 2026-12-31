"""Post hoc illustrations on the first examination only. No model fitting."""

from lab import out, g, load, coarse, offers, gains
from foundation.observe.learn import predict, attrs
from foundation.observe.probes import sites, shapes
from world import replay
from collections import defaultdict, Counter
from statistics import mean


def inspect(panel, h):
    gate = g.load(out / f"model{h}.json")["gates"]["learned"]
    keys = sorted(set(sum(gate["record"]["selected"], [])))
    groups = defaultdict(Counter)
    cases = []
    for j, seat, z in offers(panel):
        c = coarse(z)
        delta = gains(z)
        d, e = mean(delta[1:5]), mean(delta[5:])
        if d * e <= 0:
            continue
        bits = attrs(z, gate["program"])
        score, yes = predict(gate, bits)
        target = int(d > 0)
        active = [bits[i] for i in keys]
        for level, x in zip(("coarse", "active", "all"), [c, active, bits]):
            groups[level, tuple(x)][target] += 1
        cleared = bits[:8] + [0] * 4
        cases.append(
            dict(
                opening=j,
                seat=seat,
                raw=z,
                coarse=c,
                active=active,
                bits=bits,
                target=target,
                allowed=yes,
                cleared=predict(gate, cleared)[1],
                halves=[d, e],
                estimate=score,
                deltas=delta,
            )
        )
    errors = {
        level: sum(min(q[0], q[1]) for (tag, _), q in groups.items() if tag == level)
        for level in ("coarse", "active", "all")
    }
    return gate, cases, errors


def illustrate():
    panel = load("exam", 8) + load("exam", 9)
    errors = []
    for h in range(8):
        gate, rows, e = inspect(panel, h)
        errors.append(e)
    gate, rows, _ = inspect(panel, 1)
    a, b, c = next(
        (a, b, c)
        for a in rows
        if a["target"] == a["allowed"] == 1 and not a["cleared"]
        for b in rows
        if b["opening"] != a["opening"]
        and b["target"] == b["allowed"] == 0
        and a["coarse"] == b["coarse"]
        for c in rows
        if c["opening"] not in (a["opening"], b["opening"])
        and c["active"] == a["active"]
        and c["target"] == 0
        and c["coarse"] == a["coarse"]
    )
    sample = []
    for case in (a, b, c):
        z = case.pop("raw")
        active = []
        for _, orbit, direction, field in gate["program"][:8]:
            near = [sites(m, orbit) for m in z[2]]
            hits = [[p for p in sq if z[4][field] >> p & 1] for sq in near]
            active.append(
                dict(
                    near=near,
                    hits=hits,
                    channel=field,
                    offset=shapes[orbit],
                    direction=direction,
                )
            )
        sample.append(
            dict(
                case,
                board=replay("o", bytes.fromhex(z[0])),
                actions=z[2],
                prefix=z[0],
                readings=active,
            )
        )
    return dict(
        errors=errors,
        sample=sample,
        program=gate["program"],
        projections=gate["projections"],
    )


if __name__ == "__main__":
    result = illustrate()
    print(result["errors"])
    for r in result["sample"]:
        print(
            r["opening"],
            r["seat"],
            r["coarse"],
            r["active"],
            r["halves"],
            r["bits"],
            r["cleared"],
        )
    g.write(out / "examples.json", result)
