"""Independent evidence accounting. No native inference binary or solver needed."""

from check import *
from measure import count
from audit8 import data
from play import recognise, index_program
from statistics import mean, stdev
from copy import deepcopy
import tempfile

modes = ["combined", "quiet", "force", "repeat"]


def panel(tag, ps, grades):
    stats = Counter()
    ids = set()
    unique = set()
    over = set()
    arms = {m: Counter() for m in modes}
    examples = []
    for h in range(6):
        g = load(f"compiled{h}")
        ix = index_program(g)
        rows = load(tag + str(h))
        for i, p in enumerate(ps):
            active = recognise(ix, p)
            record = rows.get(str(i)) if isinstance(rows, dict) else rows[i]
            if not active:
                assert record is None or (
                    not record[2] and set(record[1]) == {record[0]}
                )
                continue
            a, dec, hits = record
            assert active == list(map(tuple, hits))
            y = grades[i]
            stats["matched"] += 1
            over.add(i)
            stats["overlap"] += len(hits) > 1
            # One invocation per root. A veto invokes fallback only when
            # it actually rejects the incumbent. Positive grants take priority.
            grants = [g["rules"][k] for k, r in hits if g["rules"][k][2] < 0]
            bans = [
                g["rules"][k]
                for k, r in hits
                if g["rules"][k][2] == (6 - a if r else a)
            ]
            if grants:
                stats["commit"] += 1
                stats["quiet_commit"] += grants[0][3]
            elif bans:
                stats["reject"] += 1
                stats["quiet_reject"] += any(rule[3] for rule in bans)
            else:
                assert a == dec[0]
            for k, r in hits:
                tests, node, d, quiet = g["rules"][k]
                col = d if d >= 0 else g["strategy"][node][0]
                assert y[6 - col if r else col] == (-1 if d >= 0 else 1)
                stats["claims"] += 1
                if quiet:
                    unique.add(i)
                    ids.add((h, k))
                    stats["quiet"] += 1
                    stats["quiet_veto"] += d >= 0
                    stats["quiet_mirror"] += r
                _, leaves = replay(g, k, r, p)
                stats["lines"] += sum(leaves.values())
            for mode, b in zip(modes, dec, strict=True):
                if a == b:
                    continue
                delta = y[b] - y[a]
                arms[mode]["changed"] += 1
                arms[mode][["neutral", "gain", "loss"][(delta > 0) - (delta < 0)]] += 1
                if mode == "combined" and delta:
                    examples.append(
                        [h, i, a, b, y[a], y[b], max(u for u in y if u != None)]
                    )
    return dict(
        stats=stats,
        unique_hits=len(over),
        quiet_boards=len(unique),
        quiet_rules=len(ids),
        arms=arms,
        changes=examples,
    )


def conditions():
    it = iter(load("replygrades"))
    examples = []
    cuts = Counter()
    for x in load("response"):
        h = x["h"]
        k = x["k"]
        q = x["q"]
        p = x["p"]
        g = load(f"compiled{h}")
        src = load(f"proof{h}")[k]
        assert signature(p) != signature(src[0])
        plays, leaves = replay(g, k, x["mirror"], p)
        assert not win(q) and not any(win(q + c, True) for c in legal(q))
        assert plays[q[:-1]] == int(q[-1])
        wins = {}
        common = 127
        for c in legal(q):
            y = next(it)
            m = plays[q + c]
            assert y[m] == 1 and x["answers"][c] >> m & 1
            wins[c] = [j + 1 for j, v in enumerate(y) if v == 1]
            common &= x["answers"][c]
        assert x["common"] == common
        if not common:
            examples.append(
                dict(
                    h=h,
                    k=k,
                    i=x["i"],
                    common=sorted(set.intersection(*map(set, wins.values()))),
                    win=wins,
                    lines=sum(leaves.values()),
                    forcing=x["forcing"],
                )
            )
        if x["i"] == 23041:
            head = g["rules"][k][1]
            for action in set(g["strategy"][head][1]):
                mutant = deepcopy(g["strategy"])
                branches = mutant[head][1]
                mutant[head][1] = [-1 if a == action else a for a in branches]
                try:
                    verify_rule(mutant, g["rules"][k], src)
                except AssertionError:
                    cuts["missing"] += 1
                else:
                    raise AssertionError("missing reply passed")
            for c in legal(q):
                bad = deepcopy(g["strategy"])
                old = bad[head][1][int(c)]
                bad[head][1][int(c)] = -1
                try:
                    verify_rule(bad, g["rules"][k], src)
                except AssertionError:
                    cuts["single"] += 1
                else:
                    raise AssertionError("single cut passed")
                assert old >= 0
            assert wins["2"] == [3] and wins["5"] == [4]
    assert next(it, None) == None
    return dict(branching=examples, failed_checks=cuts)


def games():
    starts = load("starts")
    assert len(set(signature(p[:6]) for p in starts)) == len(starts) == 320
    out = {}
    logs = []
    for mode in modes:
        mat = []
        c = Counter()
        for h in range(6):
            vals = []
            for p, pair in zip(starts, load("games" + str(h))[mode], strict=True):
                logs.append("R " + bytes(map(int, p)).hex())
                vals.append(50 + 25 * sum(r[1] for r in pair))
                for seat, (line, y, tr) in enumerate(pair):
                    logs.append(
                        "G " + bytes(map(int, line)).hex() + " " + str(y * (-1) ** seat)
                    )
                    c["WDL"[1 - y]] += 1
                    for i, (a, t) in zip(range(seat, len(line), 2), tr, strict=True):
                        c["turns"] += 1
                        c["committed"] += bool(t)
                        c["different"] += int(line[i]) != a
            mat.append(vals)
        panels = []
        for l in [0, 160]:
            z = list(map(mean, zip(*(v[l : l + 160] for v in mat), strict=True)))
            panels.append(
                [mean(z), 1.975 * stdev(z) / 160**0.5, mean(mat[0][l : l + 160])]
            )
        out[mode] = dict(results=c, panels=panels)
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "grid"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", home.parent / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        out["grid"] = subprocess.check_output(
            [exe], input="\n".join(logs) + "\n", text=True
        ).strip()
    return out


def run():
    ps = load("roots")
    rep = load("rep")
    archived = [p for p, *_ in data()]
    seen = set(map(signature, prior("roots") + archived))
    for roots in (ps, load("starts"), rep):
        ids = set(map(signature, roots))
        assert len(ids) == len(roots) and not seen & ids
        seen.update(ids)
    for h in range(6):
        assert load(f"diagnostic{h}")[401] == [3, [3] * 4, []]
    return dict(
        ceiling=count(),
        fresh=panel("sample", ps, load("newgrades")),
        rep=panel("rep", rep, dict(zip(load("which"), load("repgrades"), strict=True))),
        cases=conditions(),
        games=games(),
    )


if __name__ == "__main__":
    d = run()
    print(json.dumps(d))
    if "--record" in sys.argv:
        save("accounting", d)
    else:
        assert d == load("accounting")
        for key in ("fresh", "rep"):
            d[key]["stats"] = {
                k: v
                for k, v in d[key]["stats"].items()
                if k not in ("commit", "reject", "quiet_commit", "quiet_reject")
            }
        assert d == load("summary")
