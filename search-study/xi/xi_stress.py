"""Post-confirmation stress probes. Keep every original choice frozen."""

from statistics import mean
import tempfile
from lattice import (
    out,
    work,
    read,
    put,
    offer,
    execute,
    cpu,
    panel,
    decode,
    frozen,
    modes,
    key,
    samples,
    interval,
)
from xi_frontier import bits, sizes, byhistory
from xi_learn import folder, restrict
from xi_fresh import prior
from branches import arena
from examine import prove
from lattice import original_wins

dest = out / "stress"
dest.mkdir(exist_ok=True)


def additional():
    roots = read(out / "end.json.gz")
    for h in range(12):
        t = cpu()
        rows = []
        for r, a in zip(
            read(out / f"lattice-{h}.gz"), read(out / f"fresh-{h}.gz"), strict=True
        ):
            j = r["j"]
            base, b, _, _ = offer(h, j)
            weights = frozen(b) + r["weights"]
            with tempfile.TemporaryDirectory(dir=work) as d:
                f = panel(h, base, b, d)
                wins = execute(f, b, weights, roots, "wins")
                atom = execute(
                    f,
                    b,
                    [weights[i] for i in [0, *bits]],
                    read(out / f"direct-{h}.gz"),
                    "duels",
                )
            picks = read(out / "picks.json")[10 * h + j]
            for i, k in enumerate(modes):
                for name, m in picks[k].items():
                    assert (
                        wins[256 * i + m] == a["wins"][a["names"].index(k + "-" + name)]
                    )
            rows.append(
                dict(
                    wins=wins,
                    pairs=atom,
                    novel=[t[1:4] not in [v[1:4] for v in base] for t in b],
                )
            )
        put(dest / f"all-{h}.gz", rows)
        elapsed = cpu() - t
        print(h, round(elapsed, 3), flush=True)
        if not (dest / f"time-{h}.json").exists():
            put(dest / f"time-{h}.json", elapsed)


def gain(x, y):
    return (y & ~x).bit_count(), (x & ~y).bit_count()


def good(x, y):
    return y != x and x & y == x


def calculate():
    cases = []
    full = []
    cuts = (1 << 512) - 1
    for h in range(12):
        for r, a in zip(
            read(out / f"lattice-{h}.gz"), read(dest / f"all-{h}.gz"), strict=True
        ):
            j = r["j"]
            picks = read(out / "picks.json")[10 * h + j]
            z = list(map(decode, a["wins"]))
            before = list(map(decode, r["wins"]))
            row = dict(h=h, j=j, novel=sum(a["novel"]))
            for i, k in enumerate(modes):
                q = slice(256 * i, 256 * i + 256)
                orig = before[q]
                fresh = z[q]
                combined = [(y << 512) | x for x, y in zip(orig, fresh)]
                panels = [
                    orig,
                    [y & cuts for y in fresh],
                    [y >> 512 for y in fresh],
                    fresh,
                    combined,
                ]
                choices = [
                    {m for m, v in enumerate(ws) if good(ws[0], v)} for ws in panels
                ]
                m = picks[k]["maximum"]
                matched = [v for v in range(256) if sizes[v] == sizes[m]]
                row[k] = dict(
                    any=[bool(s) for s in choices],
                    locked=[m in s for s in choices],
                    intersect=len(set.intersection(*choices)),
                    both=len(choices[0] & choices[3]),
                    total=len(choices[-1]),
                    mean_random=mean(int(v in choices[3]) for v in matched),
                    matched_net=fresh[m].bit_count()
                    - mean(fresh[v].bit_count() for v in matched),
                    minimal=min((sizes[v] for v in choices[4]), default=None),
                )
            both = joint = 0
            for i, m in enumerate(bits):
                if good(before[0], before[m]) and good(z[0], z[m]):
                    both += 1
                    prev = sum(map(int, r["pairs"][m]))
                    curr = sum(map(int, a["pairs"][1 + i]))
                    if prev > 64 and curr > 256:
                        joint += 1
                        cases.append(
                            dict(
                                h=h,
                                j=j,
                                m=m,
                                novel=a["novel"][i],
                                orig=gain(before[0], before[m]),
                                fresh=gain(z[0], z[m]),
                                points=[prev, curr],
                            )
                        )
            row.update(both=both, joint=joint)
            full.append(row)
    put(dest / "survivors.json", cases)
    put(dest / "comparison.json", full)
    print(
        "slots novel both joint",
        *[sum(r[k] for r in full) for k in ("novel", "both", "joint")],
    )
    for k in modes:
        rows = [r[k] for r in full]
        print(
            k,
            *[list(map(sum, zip(*(r[m] for r in rows)))) for m in ("any", "locked")],
            "strict 3,strict 2",
            *[sum(r[m] > 0 for r in rows) for m in ("intersect", "both")],
            "adjusted pp",
            byhistory(rows, lambda r: 100 * (int(r["locked"][3]) - r["mean_random"])),
            "adjusted net",
            byhistory(rows, lambda r: r["matched_net"]),
        )


def last():
    cases = read(dest / "survivors.json")
    if not cases:
        return
    t = cpu()
    seen = prior()
    for d in [out, folder]:
        for f in [d / "end.json.gz", *d.glob("direct-*.gz")]:
            for _, a, b in read(f):
                seen.add(key(a, b))
    put(dest / "end.json.gz", samples(True, 2048, 135000000, seen))
    for h in sorted({r["h"] for r in cases}):
        items = {}
        starts = samples(False, 512, 136000000 + h, seen)
        put(dest / f"direct-{h}.gz", starts)
        for r in cases:
            if h != r["h"]:
                continue
            base, b, _, _ = offer(h, r["j"])
            name = str(r["j"]) + "-" + str(r["m"])
            other = restrict(base, b, r["m"])
            g = arena(h, dict(entry=base, trial=other), starts)
            put(dest / f"duel-{h}-{name}.gz", g)
            items[name + "base"] = base
            items[name] = other
            r["score"] = interval([v * 25 for v in g["scores"]["trial"]])
        prove(h, items, dest)
        p = read(dest / f"proof-{h}.gz")
        for r in cases:
            if h != r["h"]:
                continue
            name = str(r["j"]) + "-" + str(r["m"])
            r["test"] = gain(original_wins(p, name + "base"), original_wins(p, name))
            print(r)
    put(dest / "last.json", cases)
    if not (dest / "last-time.json").exists():
        put(dest / "last-time.json", cpu() - t)


if __name__ == "__main__":
    additional()
    calculate()
