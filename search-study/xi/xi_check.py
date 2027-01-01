"""Cross-check the vector evaluator using the original model compiler and duel engine."""

from lattice import out, read, put, offer, decode, frozen, old, cpu, modes, effective
from xi_learn import folder
from xi_frontier import measures, bits
from branches import arena, finish, batch
from splice import append


def verify():
    t = cpu()
    roots = read(old / "end.json.gz")
    strengths = []
    checked = 0
    flips = []
    for h in range(12):
        z = read(folder / f"play-{h}.gz")
        assert (
            finish(z["names"], read(folder / f"direct-{h}.gz"), z["rows"])
            == z["scores"]
        )
        history = []
        stress = read(out / f"stress/all-{h}.gz")
        for r in read(out / f"lattice-{h}.gz"):
            j = r["j"]
            base, b, lesson, _ = offer(h, j)
            picks = read(out / "picks.json")[h * 10 + j]
            ws = frozen(b) + r["weights"]
            ids = [
                0,
                255,
                85,
                426,
                *[
                    256 * i + v["maximum"]
                    for i, v in enumerate(picks[k] for k in modes)
                ],
            ]
            items = {"entry": base}
            for m in ids[1:]:
                items[str(m)] = append(
                    base, [v[1:4] + [w] for v, w in zip(b, ws[m]) if w]
                )
            raw, _ = batch(h, items, "prove", [(a, c) for _, a, c in roots])
            games = arena(h, items, lesson["private"])["scores"]
            vals = [list(map(int, q.split("|")[1].split()))[1::2] for q in raw]
            for name, v in zip(items, zip(*vals, strict=True), strict=True):
                m = 0 if name == "entry" else int(name)
                assert sum((x == 1) << i for i, x in enumerate(v)) == decode(
                    r["wins"][m]
                )
                assert games[name] == list(map(int, r["pairs"][m]))
                checked += 1
            _, g, l, p = measures(r["wins"], r["pairs"])
            net = [x - y for x, y in zip(g, l)]
            for i, bit in enumerate(bits):
                if net[bit] >= 0:
                    continue
                other = sum(m for k, m in enumerate(bits) if b[k][1:4] != b[i][1:4])
                contexts = [
                    m for m in range(256) if m & other == m and net[m + bit] > net[m]
                ]
                if contexts:
                    flips.append(
                        [h, j, bit, min(contexts, key=lambda m: (m.bit_count(), m))]
                    )
            for m in range(256):
                if m and m.bit_count() == 1:
                    assert sum(x != 0 for x in effective(b, ws[m])) <= 1
            history.append(
                [
                    sum(
                        g[m] > 0 and l[m] == 0 and stress[j]["novel"][i]
                        for i, m in enumerate(bits)
                    ),
                    sum(p[m] > 64 and g[m] > 0 and l[m] == 0 for m in bits),
                ]
            )
        strengths.append(history)
        print(h, checked, flush=True)
    print("verified", checked, "flips", len(flips))
    put(out / "cross.json", dict(checked=checked, flips=flips, counts=strengths))
    if not (out / "check-time.json").exists():
        put(out / "check-time.json", cpu() - t)


if __name__ == "__main__":
    verify()
