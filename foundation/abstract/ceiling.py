from archive import *
from check import replay
import subprocess, tempfile


def bound():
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
