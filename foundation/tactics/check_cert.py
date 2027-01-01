from report import *
from audit8 import legal, win, finishes
import tempfile, subprocess
from continuation import verify


def norm(w):
    z = tuple(int(c) - int(w[0]) for c in w)
    return min(z, tuple(-x for x in z))


def run():
    s = report()
    assert s == json.loads((home / "results/summary.json").read_text())
    checkpoints = bank("match")
    roots = bank("roots")
    p0 = data()
    q = p0[401][0] + "3"
    # An exhaustive obstruction for this particular supplied language.
    for line, expected in [(q, [("5", "5")]), (q + "55", [])]:
        assert not finishes(line)
        assert [
            (m, b)
            for m in legal(line)
            for b in legal(line + m)
            if win(line + m + b, True)
        ] == expected
    denied = old("401")["proof"]
    assert denied[q] == 4 and not any(win(q + "4" + c, True) for c in legal(q + "4"))
    assert bank("oraclepast")[401] == ["63655664", "63666435", "63666554", "65536664"]
    blocked = {signature(p) for p, *_ in p0} | set(
        map(signature, old("transfer")["roots"])
    )
    for h in range(6):
        for tape in old(f"tape{h}"):
            blocked.update(signature(p) for p, *_ in tape)
    assert len({signature(p) for p in roots} - blocked) == len(roots) == 8192 and all(
        not key(p[:6]) % 2 for p in roots
    )
    logs = []
    grid = []
    sources = []
    scope = {}
    for label, ps in [("fresh", roots), ("past", [p for p, *_ in p0])]:
        grades = (
            bank("grades") | bank("extra")
            if label == "fresh"
            else {str(i): r[2] for i, r in enumerate(p0)}
        )
        tot = Counter()
        for j, (p, args, (a, _, _)) in enumerate(
            zip(ps, bank("oracle" + label), bank(label + "0"), strict=True)
        ):
            if args:
                grid.append(" ".join([p] + args))
            pos = {int(w[0]) for w in args if len(w) % 2}
            neg = {int(w[0]) for w in args if len(w) % 2 == 0}
            if str(j) not in grades:
                assert not pos and a not in neg
                continue
            y = grades[str(j)]
            assert all(y[m] == 1 for m in pos) and all(y[m] == -1 for m in neg)
            tot["denied"] += a in neg
            tot["repairable"] += a in neg and max(v for v in y if v != None) > -1
            tot["available"] += bool(pos and y[a] != 1)
            tot["both"] += bool(pos and a in neg)
        scope[label] = dict(tot)
    for h in range(6):
        pin = bank(f"pin{h}")
        rules = pin["uses"]
        library = {tuple(w) for w, _, _, _ in rules}
        assert [sum(bool(f & mask) for _, f, _, _ in rules) for mask in (1, 2, 4)] == [
            192
        ] * 3
        assert len(library) == len(rules)
        for label in ["fresh", "past"]:
            for (a, z, hits), args in zip(
                bank(label + str(h)), bank("oracle" + label), strict=True
            ):
                assert {w for _, w in hits} == {w for w in args if norm(w) in library}
                for i, w in hits:
                    assert norm(w) == tuple(rules[i][0])
        tails = set()
        heads = set()
        for p, a, args in bank("mined" + str(h)):
            grid.append(" ".join([p] + args))
            for w in args:
                for i in range(1 - len(w) % 2, len(w), 2):
                    tails.add(norm(w[i:]))
                    if i + 2 < len(w):
                        heads.add(norm(w[i : i + 3]))
        for w, flags, *_ in rules:
            if flags & 8:
                assert (
                    tuple(w) not in tails
                    and norm(w[2:]) in tails
                    and norm(w[:3]) in heads
                )
        sources.append(tails)
        for k, gs in bank("games" + str(h)).items():
            for p, pair in zip(checkpoints, gs, strict=True):
                logs.append("R " + bytes(map(int, p)).hex())
                for seat, (line, y, record) in enumerate(pair):
                    logs.append(
                        "G " + bytes(map(int, line)).hex() + " " + str((-1) ** seat * y)
                    )
                    for i, (a, plan) in zip(
                        range(seat, len(line), 2), record, strict=True
                    ):
                        if plan:
                            grid.append(p + line[:i] + " " + line[i] + plan)
    counts = Counter()
    for r in bank("repairs"):
        for mode in ["play", "repeat"]:
            if mode not in r:
                continue
            row = r[mode]
            v = verify(roots[r["i"]], row["plays"], 11)
            assert dict(v) == row["leaves"] and not v["failure"]
            counts[mode] += 1
            counts[mode + "Leaves"] += sum(v.values())
    for x in bank("edits"):
        y = bank("grades")[str(x["i"])]
        assert x["on"] == x["back"] and y[x["on"][0]] == 1 and y[x["off"][0]] == -1
        if "veto" not in x:
            t = tuple(x["rule"][0])
            assert t not in sources[x["h"]] and any(t in z for z in sources)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "verify"
        subprocess.run(
            ["rustc", "-O", "--edition=2021", home.parent / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        games = subprocess.check_output(
            [exe], text=True, input="\n".join(logs) + "\n"
        ).strip()
        subprocess.run(
            ["clang++", "-std=c++17", "-O3", home / "grid.cpp", "-o", exe], check=True
        )
        checks = subprocess.check_output(
            [exe], text=True, input="\n".join(grid) + "\n"
        ).strip()
    return dict(oracle=scope, continuation=counts, grid=games, proofs=checks)


if __name__ == "__main__":
    result = run()
    print(result)
    doc = json.dumps(result, indent=2, sort_keys=True) + "\n"
    f = home / "results/verification.json"
    if "--record" in sys.argv:
        f.write_text(doc)
    else:
        assert f.read_text() == doc
