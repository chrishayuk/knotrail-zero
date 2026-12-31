"""Complete games. Native clocks include every probe and prior selection."""

import sys
import subprocess
import resource
import time
import random
from pathlib import Path
from hashlib import sha256

sys.path.insert(0, "foundation/repair")
import guided
from common import load, write, digest
from collect import fresh, mark
from world import ask, moves, advance, outcome

# Load the championship adapter without importing the old study's unrelated
# "evidence" module, which conflicts with Foundation's module of that name.
import types

rivals = types.ModuleType("rivals")
rivals.lab = Path("work/cup/rivals")
adapter = Path("search-study/twin/rivals.py").read_text()
assert adapter.count("from shared import external as lab") == 1
exec(
    compile(
        adapter.replace("from shared import external as lab", ""), "rivals.py", "exec"
    ),
    vars(rivals),
)
sys.modules["rivals"] = rivals
import o as cup  # noqa: E402

lab = Path("work/retain")
results = Path("foundation/retain/results")
binpath = lab / "native/pathway"


def build():
    guided.out = lab
    guided.dst = binpath.parent
    guided.stage()
    assert load(lab / "guided-source.json") == load(
        Path("foundation/repair/results/guided-source.json")
    )
    main = binpath.with_name("main.rs")
    text = main.read_text()
    for a, b in [
        ("ply: u64) -> (usize, u32)", "ply: u64, current:usize) -> (usize, u32)"),
        ("self.follow(s, 1, opponent", "self.follow(s, current, opponent"),
        ("self.follow(s, 0, opponent", "self.follow(s, 1-current, opponent"),
        ("return (0, lines);", "return (1-current, lines);"),
        ("(1, lines)\n    }", "(current, lines)\n    }"),
        ('(_, "base")', '(_, "base" | "uct")'),
        (
            "engine.witness(s, seed, ply),",
            """engine.witness(s, seed, ply, 1),
            (_, "retain") => engine.witness(s, seed, ply, previous.min(1)),""",
        ),
        (
            'engine.decide(s, "guided",',
            'engine.decide(s, if mode=="uct" {"uct"} else {"guided"},',
        ),
    ]:
        assert text.count(a) == 1, a
        text = text.replace(a, b)
    main.write_text(text)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "main.rs",
            "-o",
            "pathway",
        ],
        cwd=main.parent,
        check=True,
    )
    return digest(
        [
            load(lab / "guided-source.json"),
            sha256(main.read_bytes()).hexdigest(),
            sha256(Path(__file__).read_bytes()).hexdigest(),
        ]
    )


def play(i, p, b, role, rival, us, seat):
    log = []
    path = list(p)
    credit = [0.0, 0.0]
    previous = 2
    while legal := moves("o", b):
        side = len(path) % 2
        mode = role if side == seat else rival
        if legal == (64,):
            m = 64
            log.append([0, 0, 2, 0, 0])
        elif mode in ("edax1", "azg"):
            if mode == "edax1":
                ed = cup.engine(1)
                m = ed.choose(path)
                cpu = None
            else:
                board = {i: 1 if c == "B" else -1 for i, c in enumerate(b) if c != "."}
                start = time.process_time_ns()
                m = cup.rivals.neural([(board, 1, legal)])[0]
                cpu = (time.process_time_ns() - start) / 1e3
            log.append([None, cpu, 2, 0, 0])
        else:
            credit[side] += us
            seed = 511234000 + i * 1000 + len(path)
            q = f"{guided.state(b)} {mode} {seed} {len(path)} 100 {max(1, round(credit[side]))} {previous if side == seat else 2}"
            m, n, t, k, lines, c = ask([str(binpath)], q).split()
            m = int(m)
            if side == seat:
                previous = int(k)
            credit[side] -= float(t)
            log.append([int(n), float(t), int(k), int(lines), float(c)])
        assert m in legal, (mode, path, m)
        path.append(m)
        b = advance("o", b, m)
    score = outcome("o", b) * (-1) ** (len(path) + seat)
    return [bytes(path).hex(), score, log]


def schedule(i):
    cells = [("retain", "base", u) for u in [2000, 5000, 10000, 25000]] + [
        ("renew", "base", 5000)
    ]
    if i < 32:
        cells.extend(
            (r, x, 5000) for x in ("uct", "edax1", "azg") for r in ("base", "retain")
        )
    random.Random(751886 + i).shuffle(cells)
    return cells


def run():
    pin = build()
    seen = guided.heldout()
    for i in range(128):
        mark(seen, load(Path(f"work/repair2/game-renew-{i}.gz"))["root"])
    rng = random.Random(7351011)
    starts = [fresh(rng, seen, 8 + 8 * (i % 2)) for i in range(64)]
    for i, (p, b) in enumerate(starts):
        for role, alias in [("guided", "base"), ("uct", "uct")]:
            q = f"{guided.state(b)} {role} {i} {len(p)} 100"
            assert (
                ask(["work/othello/zero-othello"], q).split()
                == ask([str(binpath)], q.replace(role, alias) + " 0 2").split()[:2]
            )
    # Warm the external model before timing and keep absolute turn separate.
    cup.rivals.neural([({1: 1}, 1, [0, 2])])
    print("128 parity decisions passed", pin)
    records = []
    for i, (p, b) in enumerate(starts):
        for role, rival, us in schedule(i):
            path = lab / f"{i}-{role}-{rival}-{us}.gz"
            meta = dict(pin=pin, i=i, root=p, role=role, rival=rival, us=us)
            if not path.exists():
                before = resource.getrusage(resource.RUSAGE_CHILDREN)
                pair = [play(i, p, b, role, rival, us, s) for s in (0, 1)]
                total = None
                if rival == "edax1":
                    import atexit

                    ed = cup.engine(1)
                    atexit.unregister(ed.close)
                    ed.close()
                    cup.engine.cache_clear()
                    after = resource.getrusage(resource.RUSAGE_CHILDREN)
                    total = (
                        after.ru_utime
                        + after.ru_stime
                        - before.ru_utime
                        - before.ru_stime
                    )
                write(path, dict(meta, pair=pair, edax_process_seconds=total))
            rec = load(path)
            assert digest(meta) == digest({k: rec[k] for k in meta})
            for seat, (line, v, log) in enumerate(rec["pair"]):
                assert line.startswith(bytes(p).hex()) and len(log) == len(
                    line
                ) // 2 - len(p)
                assert int(ask(["work/cup/audit"], "o " + line)) == v * (-1) ** seat
            records.append(rec)
        print(i + 1, len(records) * 2, "audited")
    write(results / "ladder.gz", records)


if __name__ == "__main__":
    run()
