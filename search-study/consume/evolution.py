"""On held-out six-empty games measure both the first choice and all later choices."""

from shared_v import table, work, res, interval, store, study, load
from fast import export, names
from external import position
import gzip
import subprocess
import sys
import json
import numpy as np

arms = names[1:7]


def build():
    root = work / "player"
    source = (root / "main.rs").read_text()
    code = (
        source[: source.index("fn main()")].replace(
            "use std::collections::HashMap;", ""
        )
        + source[source.index("fn entry(") :]
        + (study / "defence.rs").read_text()
    )
    (root / "audit.rs").write_text(code)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "audit.rs",
            "-o",
            "verify",
        ],
        cwd=root,
        check=True,
    )


def cast(k):
    data = json.loads((res / f"learning-{k}.json").read_text())
    layout = [(0, "parent")]
    for arm in arms:
        for cycle in range(1, 7):
            key = f"{arm}-{cycle}"
            data[key] = [t for t in data[arm] if t[0] < 1000 + 20 * cycle]
            layout.append((names.index(arm), key))
    for j, key in [
        (7, "review"),
        (8, "review"),
        (9, "review"),
        (10, "promote"),
        (11, "witness"),
    ]:
        layout.append((j, key))
    export(k, data, "evolution", layout)
    return ["parent"] + [key for _, key in layout[1:-5]] + names[7:]


def input_rows(panel, n):
    for j, row in enumerate(gzip.open(res / f"solved-{panel}.gz", "rt")):
        if j >= n:
            return
        path, *tail = row.split()
        v = list(map(int, tail))
        yield position(path), dict(zip(v[::2], v[1::2], strict=True))


def evaluate(panel, n, k):
    labels = cast(k)
    xy, answers = zip(*input_rows(panel, n))
    f = f"continued-{panel}-{k}.gz"
    if not (res / f).exists():
        assert "run" in sys.argv
        payload = "".join(f"{a} {b}\n" for a, b in xy)
        out = subprocess.check_output(
            [work / "player/verify", str(k), "evolution"], input=payload.encode()
        )
        store(f, gzip.compress(out, mtime=0))
    ground = load(res / f"votes-{panel}-{k}.gz")
    previous = {a: bytes.fromhex(b) for a, b in ground.items()}
    table_rows = []
    for i, (row, ref) in enumerate(zip(gzip.open(res / f, "rt"), answers, strict=True)):
        oracle, seq = row.split("|")
        v = list(map(int, oracle.split()))
        assert dict(zip(v[::2], v[1::2], strict=True)) == ref
        s = list(map(int, seq.split()))
        line = {}
        for arm, move, wdl in zip(labels, s[::2], s[1::2], strict=True):
            if arm in previous or arm.endswith("-6"):
                assert previous[arm.removesuffix("-6")][i] == move
            line[arm] = (move, ref[move], wdl)
        table_rows.append(line)
    print(f, flush=True)
    return {
        arm: np.array([row[arm] for row in table_rows]) for arm in labels
    }, np.array([max(a.values()) for a in answers])


def summarize(k, panel, bank, best, stats, out):
    def win(key):
        return bank[key][:, 2] == 1

    def optimal(key):
        return bank[key][:, 1] == best

    for arm in arms:
        last = "parent"
        memory = win(last).copy()
        for j in range(1, 7):
            key = f"{arm}-{j}"
            first = optimal(key)
            z = win(key)
            prev = win(last)
            cols = [
                win("parent") & z,
                win("parent") & ~z,
                z & ~prev & ~memory,
                z & ~prev & memory,
                prev & ~z,
                first & ~optimal(last),
                ~first & optimal(last),
                z,
                (bank[key][:, 1] == 1) & ~z,
            ]
            stats.append(
                [
                    k,
                    panel,
                    arm,
                    j,
                    len(z),
                    int((best == 1).sum()),
                    int(win("parent").sum()),
                    int(first.sum()),
                    *[int(a.sum()) for a in cols],
                ]
            )
            last = key
            memory |= z
    keys = ["parent", *(a + "-6" for a in arms), *names[7:]]
    for key in keys:
        for ref in keys:
            z = win(key)
            p = win(ref)
            out.setdefault((k // 3, panel, key, ref), []).append(
                np.array(
                    [
                        z,
                        p,
                        z & ~p,
                        ~z & p,
                        bank[key][:, 0] != bank[ref][:, 0],
                        optimal(key),
                        optimal(ref),
                    ]
                )
            )


def main():
    if "run" in sys.argv:
        build()
    stats = []
    out = {}
    for k in range(6):
        for panel, n in [("random", 1024), ("shift", 512)]:
            bank, best = evaluate(panel, n, k)
            summarize(k, panel, bank, best, stats, out)
    table(
        "evolution.csv",
        "stream panel arm wave boards winnable baseline optimal retained lost new_within_arm recovered dropped corrected spoiled guaranteed abandoned",
        stats,
    )
    trials = []
    for ids, v in out.items():
        a = np.stack(v)
        trials.append(
            [
                *ids,
                a.shape[2],
                *a.sum((0, 2)).tolist(),
                *interval((a[:, 0].astype(int) - a[:, 1]).mean(0)),
            ]
        )
    table(
        "strategy.csv",
        "cohort panel arm ref positions wins refwins added lost changed correct refcorrect delta low high",
        trials,
    )


if __name__ == "__main__":
    main()
