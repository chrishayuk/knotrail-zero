"""Verify the four teaching permissions and the counterfactual verdicts."""

from audit import read, out, panel, json, subprocess, tempfile


def check():
    table = []
    fresh = panel("new-ends", 0) + panel("new-ends", 1)
    index = read("confirm-index.json")["aliases"]
    for h in range(6, 12):
        trials = read(f"branches{h}.gz")
        roots = read(f"roots{h}.gz")[2]
        for m in [1, 2]:
            tape = read(f"counter{h}-{m}.gz")
            for p, group in zip(roots, tape, strict=True):
                yield "R " + p
                for actions in group:
                    for path, d in actions:
                        yield f"L {path} {d}"
        reports = read(f"contrasts{h}.gz")
        a = index[h - 6]
        for r, seq in zip(fresh, reports, strict=True):
            assert seq[0] == r["players"][a["freshChild"]]
            assert seq[3] == r["players"][a["main"]]
            yield "R " + r["path"]
            for path, b in seq:
                yield f"T {path} {b}"
        sets = [{i for i, seq in enumerate(reports) if seq[m][1]} for m in range(4)]
        extra = set(i for i, r in enumerate(fresh) if not r["ceil"][2])
        unique = sets[3] - set.union(*sets[:3])
        costs = set.intersection(*sets[:3]) - sets[3]
        stats = dict(
            h=h,
            wins=list(map(len, sets)),
            bothOnly=sorted(unique),
            singularLoss=sorted(costs),
            bothOutside=sorted(unique & extra),
            gains=[len(sets[3] - s) for s in sets[:3]],
            losses=[len(s - sets[3]) for s in sets[:3]],
        )
        print(stats, flush=True)
        table.append(stats)
    data = json.dumps(table, sort_keys=True)
    dest = out / "lineage.json"
    if dest.exists():
        assert data == dest.read_text()
    else:
        dest.write_text(data)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        exe = out.parent / "independent.rs"
        target = d + "/check"
        subprocess.run(["rustc", "--edition=2021", "-O", exe, "-o", target], check=True)
        with subprocess.Popen([target], stdin=subprocess.PIPE, text=True) as proc:
            for line in check():
                print(line, file=proc.stdin)
        assert proc.returncode == 0
