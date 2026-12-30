"""Verify the acquired D margins against every ungated column on eight legal boards."""

from data import w, out, put, read, old, pack, snapshot, sha
from run import tool
from inspect_case import source, closure, signals, evaluate
from score import replay
from panel import options
from witness import cuts, diff, basis
from examine import state
from pathlib import Path
import shutil
import tempfile
import subprocess
import sys
import struct
import resource


def terms(k, limit):
    ts = read(snapshot(k, "D", 32))[-1]["terms"]
    depths = []
    marked = []
    for r in ts:
        dep = 1 if r[3] == -1 else depths[r[3]] + 1
        depths.append(dep)
        marked.append(r + [int(dep >= limit and r[4] >= 1200 and r[5] != 0)])
    return marked


def cases():
    lab = w / "witness"
    lab.mkdir(exist_ok=True)
    for name in ["observer", "relations", "game"]:
        shutil.copyfile(w / f"qualification/{name}.rs", lab / f"{name}.rs")
    s = (
        (old / "cubes.rs")
        .read_text()
        .replace('include!("kernel.rs");', "mod relations;")
        .replace(
            "    let path =",
            """    let raw=std::fs::read_to_string(std::env::args().nth(2).unwrap()).unwrap();
    let mut weights=raw.split_whitespace().map(|s|s.parse::<i32>().unwrap());
    let table=relations::Rules::new((0..8).map(|_|std::array::from_fn(|_|weights.next().unwrap())).collect());
    let packed=|a,b|table.complete(a,b,0,64,true);
    let path =""",
        )
    )
    (lab / "witness.rs").write_text(s)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-Ccodegen-units=1",
            "witness.rs",
            "-o",
            "scan",
        ],
        cwd=lab,
        check=True,
    )
    paths = [
        bytes.fromhex(case[0])
        for prefix in ("", "confirm/", "continuation/")
        for case in read(out / (prefix + "end.json.gz"))
    ]
    inputs = "".join(" ".join(map(str, r)) + "\n" for r in paths)
    result = []
    for j in range(3):
        ids = [(k, level) for k in range(j, 12, 3) for level in (2, 3)]
        table = source((j + 1) % 3)[1]
        (lab / "table").write_text(" ".join(str(n) for row in table for n in row))
        (lab / "models").write_text(
            "".join(
                " ".join(str(v) for r in terms(k, limit) for v in r) + "\n"
                for k, limit in ids
            )
        )
        answer = subprocess.check_output(
            ["./scan", "models", "table"], cwd=lab, input=inputs, text=True, timeout=120
        )
        for line in answer.splitlines():
            q, i, ply, a, b, node, total, dependent, *choices = map(int, line.split())
            h, level = ids[q]
            item = dict(
                k=h,
                depth=level,
                prefix=list(paths[i][:ply]),
                choices=choices,
                moves=[a, b],
                node=node,
                total=total,
                dependent=dependent,
            )
            result.append(item)
        print("base", j, "witnesses", len(answer.splitlines()), flush=True)
    return result


def certify(case, native):
    k = case["k"]
    base = (k + 1) % 3
    marked = terms(k, case["depth"])
    a, b = case["moves"]
    rows = []
    worlds = []
    observed = []
    later = []
    untouched = []
    sizes = []
    for index in range(8):
        path = bytes(
            case["prefix"]
            + [case["choices"][2 * j + ((index >> j) & 1)] for j in range(3)]
        )
        board, c = replay(path.hex())
        moves = options(board, c)
        assert a in moves and b in moves
        x, y = state(board, c)
        rows.append((f"0 0 {x} {y} " + " ".join(f"{m} 0" for m in moves)).encode())
        sizes.append(moves)
        raw = [0 if t == "." else 1 if t == c else 2 for t in board]
        worlds.append(closure(raw, source(base)[1]))
        s = evaluate("".join(board), c, base, [t[:6] for t in marked])
        untouched.append(s[b][1] - s[a][1])
        observed.append(s[b][0] - s[a][0] - untouched[-1])
        later.append(
            sum(
                tb - ta
                for t, ta, tb in zip(marked, s[a][2], s[b][2], strict=True)
                if t[6]
            )
        )
    groups = cuts(worlds)
    assert (
        diff(observed) == case["total"] != 0 and diff(later) == case["dependent"] != 0
    )
    for p in [a, b]:
        fs = [signals(x, p) for x in worlds]
        for u, v in basis:
            assert diff([(f[u] & f[v]).bit_count() for f in fs]) == 0
    if native:
        with tempfile.TemporaryDirectory(dir=w) as folder:
            root = Path(folder)
            shutil.copy2(w / "learn", root / "learn")
            shutil.copyfile(w / f"{k}-D-32.db", root / "state")
            (root / "input").write_bytes(pack(k + 1, rows))
            tool(root, "vi-check", "state", "input", "answer")
            result = (root / "answer").read_bytes()
            cursor = 0
            for i, actions in enumerate(sizes):
                z = struct.unpack_from("<" + "i" * len(actions), result, cursor)
                cursor += 4 * len(actions)
                assert (
                    z[actions.index(b)] - z[actions.index(a)]
                    == untouched[i] + observed[i]
                )
            assert list(struct.unpack_from("<8Q", result, cursor)) == [
                sum(1 << j for j, t in enumerate(world) if t > 2) for world in worlds
            ]
            case["graph"] = sha(result)
    return dict(
        case,
        groups=groups,
        learned=observed,
        dependent_part=later,
        base_margin=untouched,
    )


if __name__ == "__main__":
    filename = out / "certificates.json.gz"
    if "scan" in sys.argv:
        evidence = [certify(case, True) for case in cases()]
        put(filename, evidence)
        print(
            "CPU compiler, search and graph checks",
            resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime,
        )
    for d in read(filename):
        assert d == certify(
            {
                k: v
                for k, v in d.items()
                if k not in ["groups", "learned", "dependent_part", "base_margin"]
            },
            False,
        )
    print("verified", [(d["k"], d["depth"]) for d in read(filename)])
