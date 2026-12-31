from base import *
import tempfile, subprocess, functools, operator


def run():
    roots = earlier("roots")
    grades = earlier("abstract_grades")
    pool = {roots[int(j)]: j for j in earlier("newCeiling")}
    lines = []
    for j, (p, (a, *_), y) in enumerate(
        zip(roots, earlier("actions0"), grades, strict=True)
    ):
        if p not in pool:
            continue
        lines.append(
            f"{p} {a} {sum(1<<m for m,v in enumerate(y) if v==1)} {int(y[a]==-1)}"
        )
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "scope"
        subprocess.run(
            ["clang++", "-O3", "-std=c++17", here / "scope.cpp", "-o", exe], check=True
        )
        z = subprocess.check_output([exe], input="\n".join(lines) + "\n", text=True)
    result = []
    for s in z.splitlines():
        p, *v = s.split()
        side, m, n, typ, *ys = map(int, v)
        common = functools.reduce(operator.and_, ys, 127)
        result.append([int(pool[p]), side, m, n, typ, ys, common])
    assert {str(t[0]) for t in result} == set(pool.values())
    for n in range(3, 7):
        for side in (0, 1, 2):
            rows = [x for x in result if x[3] == n and (side == 2 or x[1] == side)]
            allids = {x[0] for x in rows}
            same = {x[0] for x in rows if x[-1]}
            quiet = {x[0] for x in rows if not x[4]}
            diff = {x[0] for x in rows if not x[4] and not x[-1]}
            print(
                2 * n - 1, side, len(allids), len(quiet), len(diff), len(allids - same)
            )
    save("scope", result)


if __name__ == "__main__":
    run()
