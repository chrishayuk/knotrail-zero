from archive import *
from check import replay
import subprocess, tempfile


def bound(fresh=False):
    nodes = []
    grants = []
    keys = []
    for h in range(6):
        g = old("compiled" + str(h))
        offset = len(nodes)
        for a, ch in g["strategy"]:
            nodes.append([a] + [i + offset if i >= 0 else -1 for i in ch or [-1] * 7])
        for k, (_, head, d, _) in enumerate(g["rules"]):
            grants.append([head + offset, d])
            keys.append([h, k])
    rows = [[len(nodes), len(grants)]] + nodes + grants
    ps = old("roots")
    ys = old("newgrades")
    ds = old("sample0")
    before = old("coverage")
    if fresh:
        ps = read("roots")
        ys = read("abstract_grades")
        ds = read("actions0")
        from assess import home

        with tempfile.TemporaryDirectory() as td:
            cmd = Path(td) / "ceiling"
            subprocess.run(
                ["clang++", "-std=c++17", "-O3", home / "ceiling.cpp", "-o", cmd],
                check=True,
            )
            tape = "".join(f"{p} {r[0]}\n" for p, r in zip(ps, ds, strict=True))
            lines = subprocess.check_output([cmd], input=tape, text=True).splitlines()
        before = {}
        for i, (line, p, y, (a, *_)) in enumerate(zip(lines, ps, ys, ds, strict=True)):
            q, *v = line.split()
            assert p == q
            u, b = map(int, v[-2:])
            if u >= 0:
                assert y[u] == 1
            if b >= 0:
                assert y[a] == -1
            if y[a] < max(z for z in y if z is not None) and max(u, b) >= 0:
                before[str(i)] = []
    for key in before:
        i = int(key)
        y = ys[i]
        a = ds[i][0]
        good = sum(1 << j for j, x in enumerate(y) if x == 1)
        rows.append([i, ps[i], a, good, int(y[a] == -1)])
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "bind"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", here / "bind.cpp", "-o", exe], check=True
        )
        lines = subprocess.check_output(
            [exe], text=True, input="".join(" ".join(map(str, r)) + "\n" for r in rows)
        )
    out = {}
    for line in lines.splitlines():
        i, base, u, a, v, b = line.split()
        if not fresh:
            assert int(base) == len(before[i])
        proofs = []
        for case in (a, b):
            if case == "-":
                continue
            j, s = case.split(".")
            h, k = keys[int(j)]
            g = old(f"compiled{h}")
            # Only the policy is permuted. Geometry stays fixed.
            m = list(map(int, s))
            for r in g["rules"]:
                if r[2] >= 0:
                    r[2] = m[r[2]]
            for row in g["strategy"]:
                c = row[1]
                row[:] = [m[row[0]], [c[m.index(j)] for j in range(7)] if c else []]
            _, leaves = replay(g, k, False, ps[int(i)])
            proofs.append([h, k, s, sum(leaves.values())])
        out[i] = [int(base), int(u), int(v), proofs]
    assert set(out) == set(before)
    return out


if __name__ == "__main__":
    out = bound()
    print(
        [sum(x[i] > 0 for x in out.values()) for i in range(3)],
        sum(bool(x[3]) for x in out.values()),
    )
    record("ceiling", out)
    if "--fresh" in sys.argv:
        f = bound(True)
        print(
            len(f),
            [sum(x[i] > 0 for x in f.values()) for i in range(3)],
            sum(bool(x[3]) for x in f.values()),
            "117",
            f.get("117"),
        )
        record("newCeiling", f)
