"""Assess the UCT 16 dissent used for selection against the later UCT 64 visit counts."""

from pathlib import Path
from tempfile import TemporaryDirectory
from curriculum import (
    out,
    work,
    read,
    put,
    write_panel,
    panel_models,
    source,
    invoke,
    controls,
    sha,
)


def count(panel, h, m):
    tip = source(h)["hist"][-1]
    n = [0] * 5
    example = None
    for j, r in enumerate(read(out / f"{m}-{h}.gz")):
        write_panel(h + 1, panel_models(h, tip["terms"]), panel)
        assert r["panel"] == sha(panel.read_bytes())
        inputs = [
            (a, b, (91000000 + h * 100 + j) * 100 + g, k)
            for g, game in enumerate(r["records"])
            for k, (_, a, b, *visits) in enumerate(game)
        ]
        lines = invoke(panel, "observe", inputs).splitlines()
        assert len(lines) == 120
        for g, game in enumerate(r["records"]):
            before = sum(n[:3])
            for k, (_, a, b, *v) in enumerate(game):
                aa, bb, choice, entry, flat, base, probe, mask, nm = map(
                    int, lines[g * 10 + k].split()
                )
                assert (aa, bb, mask, nm) == (
                    a,
                    b,
                    r["fingerprints"][g][k],
                    len(v) // 2,
                )
                if choice == entry == flat and choice != probe:
                    visits = dict(zip(v[::2], v[1::2]))
                    diff = visits[probe] - visits[choice]
                    n[0 if diff > 0 else 1 if diff < 0 else 2] += 1
                    best = max(visits.values())
                    n[3] += visits[probe] == best
                    n[4] += visits[choice] == best
                    if example is None and diff > 0 and visits[probe] == best:
                        example = dict(
                            history=h,
                            lesson=j,
                            start=g,
                            step=k,
                            consensus=choice,
                            probe=probe,
                            visits=v,
                        )
            d = r["decisions"][g]
            assert sum(n[:3]) - before == d["x"][d["choice"]][2]
        tip = r["fit"]["after"]
    return dict(tally=n, example=example)


if __name__ == "__main__":
    with TemporaryDirectory(dir=work) as d:
        result = {}
        for m in controls + ["learned"]:
            rows = [count(Path(d) / "current", h, m) for h in range(12)]
            result[m] = rows
            print(m, [sum(x) for x in zip(*(r["tally"] for r in rows))], flush=True)
        put(out / "challengers.gz", result)
