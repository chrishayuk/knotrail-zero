"""All means and intervals use roots or paired starts as sampling units."""

from pathlib import Path
from collections import defaultdict, Counter
from statistics import mean, stdev
import gzip
import json


def read(name):
    return json.loads(
        gzip.decompress((Path(__file__).parent / "results" / name).read_bytes())
    )


def ci(vals, scale=100):
    v = list(vals)
    if len(v) < 10:
        return f"{mean(v) * scale:.2f} (descriptive)"
    m = mean(v) * scale
    w = 1.96 * stdev(v) * scale / len(v) ** 0.5
    return f"{m:.2f} [{m - w:.2f}, {m + w:.2f}]"


def connect(rows):
    scores = defaultdict(list)
    saved = [0] * 6
    examples = []
    for r in rows:
        y = {int(i): v for i, v in r["wdl"].items()}
        a, b = r["source"]
        best = max(y.values())
        proposals = [m for m, _ in r["players"]]
        new = set(y) - {a, b}
        scores["A"].append(int(y[a] == best))
        scores["B"].append(int(y[b] == best))
        scores["both miss"].append(int(max(y[a], y[b]) < best))
        scores["permissions"].append(sum(a != q for m, q in r["players"]))
        if not new:
            continue

        def good(m):
            return int(y[m] == best)

        hits = list(map(good, proposals))
        for label in (
            ["unused"]
            + (["both miss"] if max(y[a], y[b]) < best else [])
            + (["missed win"] if best == 1 and max(y[a], y[b]) < best else [])
        ):
            scores[label + " proposed"].append(mean(hits))
            scores[label + " random"].append(mean(map(good, new)))
        if max(y[a], y[b]) < best:
            saved = [x + t for x, t in zip(saved, hits)]
            if all(hits) and best == 1 and sum(map(good, new)) == 1:
                examples.append(r["path"])
    print(
        f"A optimal {sum(scores['A'])}/{len(rows)}, B {sum(scores['B'])}, missed by both {sum(scores['both miss'])}. Overrides {sum(scores['permissions'])}. Repairs by fit {saved}.\n"
    )
    for k in ["unused", "both miss", "missed win"]:
        v = scores[k + " proposed"]
        w = scores[k + " random"]
        if len(v) > 1:
            print(
                f"* {k}, n={len(v)}. Optimal proposal {mean(v):.2%}, uniform {mean(w):.2%}, paired pp {ci(a - b for a, b in zip(v, w))}"
            )
    print(
        f"\nUnique forced win recovered by all six generators on {len(examples)} roots. First examples {examples[:3]}.\n"
    )


def direct():
    print("## Connect Four\n")
    for name, rows in [("Late", read("c-test.gz")[:-1]), ("Middle", read("middle.gz"))]:
        print(f"### {name}\n")
        for p in (rows[:512], rows[512:], rows):
            connect(p)


def duration():
    print("## Othello conditional release\n")
    panels = [
        read(f"o{j}.gz")["proofs"] | read(f"ablate{j}.gz")["proofs"] for j in range(2)
    ]
    for j, d in enumerate(
        panels + [dict((k, panels[0][k] + panels[1][k]) for k in panels[0])]
    ):
        print("### " + ["First", "Second", "Combined"][j] + "\n")

        def wins(k):
            return {i for i, r in enumerate(d[k]) if r[0]}

        a, b = wins("A0"), wins("B0")
        print(f"A {len(a)}, B {len(b)}.\n")
        print(
            "| Comparison | Gains | Losses | Net pp [95% CI] | Net by history | Wins outside A and B |\n|---|---:|---:|---:|---|---:|"
        )
        for role, ref in [
            ("hold", "A"),
            ("renew", "A"),
            ("learn", "A"),
            ("learn", "hold"),
            ("learn", "renew"),
            ("learn", "visible"),
            ("learn", "restart"),
        ]:
            gains = []
            losses = []
            extra = []
            changes = []
            for h in range(6):
                f = wins(role + str(h))
                base = a if ref == "A" else wins(ref + str(h))
                gains.append(len(f - base))
                losses.append(len(base - f))
                extra.append(len(f - a - b))
                changes.append(
                    [int(i in f) - int(i in base) for i in range(len(d["A0"]))]
                )
            print(
                f"|{role} vs {ref}|{mean(gains):.2f}|{mean(losses):.2f}|{ci(map(mean, zip(*changes)))}|{[x - y for x, y in zip(gains, losses)]}|{mean(extra):.2f}|"
            )
        print()
        for m in ["renew", "learn"]:
            counts = [
                r[2] for key, rows in d.items() if key.startswith(m) for r in rows
            ]
            print(
                m,
                "opportunities, switches, action changes across visited proof nodes",
                list(map(sum, zip(*counts))),
                "\n",
            )


def ladder():
    cells = defaultdict(list)
    for r in read("ladder.gz"):
        cells[r["role"], r["rival"], r["us"]].append(r)
    print("## Guided\n")
    print(
        "| Player | Opponent | ms | W/D/L | Score % [95% CI] | Player ms | Opponent ms | Player sims | Lines | Probe CPU s |\n|---|---|---:|---|---:|---:|---:|---:|---:|---:|"
    )
    points = {}
    for key in sorted(cells):
        role, other, us = key
        games = sorted(cells[key], key=lambda r: r["i"])
        assert [r["i"] for r in games] == list(range(64 if other == "base" else 32))
        w = Counter()
        own = []
        opp = []
        pairs = []
        edax = 0
        for r in games:
            pairs.append(mean((v + 1) / 2 for _, v, _ in r["pair"]))
            edax += r["edax_process_seconds"] or 0
            for seat, (_, v, log) in enumerate(r["pair"]):
                w[v] += 1
                own.extend(z for z in log[seat::2] if z[0] != 0)
                opp.extend(z for z in log[1 - seat :: 2] if z[0] != 0)
        points[key] = pairs
        cpu = (
            edax * 1e3 / len(opp) if other == "edax1" else mean(z[1] for z in opp) / 1e3
        )
        print(
            f"|{role}|{other}|{us / 1000:g}|{w[1]}/{w[0]}/{w[-1]}|{ci(pairs)}|{mean(z[1] for z in own) / 1e3:.4f}|{cpu:.4f}|{mean(z[0] for z in own):.1f}|{sum(z[3] for z in own)}|{sum(z[4] for z in own) / 1e6:.4f}|"
        )
    print()
    for r in ("base", "uct", "edax1", "azg"):
        ref = "renew" if r == "base" else "base"
        print(
            f"* Retain minus {ref} vs {r}, 5 ms, paired pp {ci(x - y for x, y in zip(points['retain', r, 5000], points[ref, r, 5000]))}"
        )
    print()
    charges = [t for pair in read("charge.gz") for game in pair for t in game]
    timed = [t[-1] for t in charges if t[-1]]
    print(
        "Replay decisions",
        len(charges),
        "with differing priors",
        sum(t[3][0] != t[3][1] for t in charges),
        "where search followed selected vs other",
        sum(t[3][0] != t[3][1] and t[3][2] == t[3][0] for t in charges),
        sum(t[3][0] != t[3][1] and t[3][2] == t[3][1] for t in charges),
        ". Subsequent policy changes",
        sum(t[1] < 2 and t[1] != t[2] for t in charges),
        "\n",
    )
    for k in ("base", "static", "renew"):
        shifts = [
            sum(row[3 + j] != row[6][k][j] for row in read("impact.gz"))
            for j in range(3)
        ]
        print(
            f"* Substituting {k} changes policy, prior, final action on {shifts} of {len(charges)} replays"
        )
    print("\nTimed roots", len(timed), "\n")
    for role in ["retain", "full"]:
        print(
            role,
            "mean simulations, charged µs, probe µs",
            [round(mean(t[role][i] for t in timed), 2) for i in (3, 4, 5)],
            "\n",
        )
    print(
        "Paired simulation change by opening",
        ci(
            [
                mean(
                    t["retain"][3] - t["full"][3]
                    for game in pair
                    for t in [game[0][-1]]
                    if t
                )
                for pair in read("charge.gz")
                if all(pair)
            ],
            1,
        ),
    )


if __name__ == "__main__":
    print("# Frozen qualification receipts\n")
    direct()
    duration()
    ladder()
