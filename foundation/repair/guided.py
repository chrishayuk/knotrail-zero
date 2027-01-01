"""Bounded CPU games. Test-only native adapter, frozen model files untouched."""

from common import Path, out, digest, write, load
from repair_exam import heldout, fresh, sealed
from world import moves, advance, outcome, ask
from random import Random
from hashlib import sha256
import shutil
import subprocess

roles = ("commit", "renew", "literal", "static")
budget = 2000
dst = out / "native"
exe = dst / "pathway"


def stage():
    dst.mkdir(exist_ok=True)
    for f in Path("work/othello").glob("*.rs"):
        shutil.copyfile(f, dst / f.name)
    main = dst / "main.rs"
    text = main.read_text().split("fn main()")[0]
    clock = Path("search-study/twin/othello.rs").read_text()
    for before, after in [
        ("n: u32) ->", "n:u32,start:f64,us:f64,fit:usize) ->"),
        (
            '"guided" | "champion" => self.propose(s, ms, 0)',
            '"guided" | "champion" => self.propose(s, ms, fit)',
        ),
        ("Config::new(n)", "Config::new(if us>0. {u32::MAX} else {n})"),
        (
            "u.run();",
            "if us>0. {loop {u.simulate();if u.sims>=2 && cpu()-start>=us {break}}}else{u.run();}",
        ),
    ]:
        assert text.count(before) == 1
        text = text.replace(before, after)
    text += clock[clock.index("fn cpu()") : clock.index("fn ab(")]
    main.write_text(text + Path("foundation/repair/pathway.rs").read_text())
    sources = {p.name: sha256(p.read_bytes()).hexdigest() for p in dst.glob("*.rs")}
    write(out / "guided-source.json", sources)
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
        cwd=dst,
        check=True,
    )
    return digest(
        [sources, budget, roles, sha256(Path(__file__).read_bytes()).hexdigest()]
    )


def state(b):
    return " ".join(
        str(sum(1 << i for i, c in enumerate(b) if c == side)) for side in "BW"
    )


def play(i, root, b, role, seat):
    path = list(root)
    credit = [0.0, 0.0]
    binding = [2, 2]
    log = []
    while legal := moves("o", b):
        ply = len(path)
        side = ply % 2
        kind = role if side == seat else "base"
        if legal == (64,):
            m = 64
            log.append([0, 0, binding[side], 0, 0])
        else:
            credit[side] += budget
            seed = 966700000 + i * 1000 + ply
            query = f"{state(b)} {kind} {seed} {ply} 100 {max(1,round(credit[side]))} {binding[side]}"
            action, n, t, k, lines, probe = ask([str(exe)], query).split()
            m = int(action)
            assert m in legal
            if kind in ("commit", "literal") and binding[side] != 2:
                assert int(k) == binding[side] and int(lines) == 0
            binding[side] = int(k)
            credit[side] -= float(t)
            log.append([int(n), float(t), int(k), int(lines), float(probe)])
        b = advance("o", b, m)
        path.append(m)
    score = outcome("o", b) * (-1) ** (len(path) + seat)
    return [bytes(path).hex(), score, log]


def tournament():
    sealed()
    pin = stage()
    seen = heldout()
    for j in range(2):
        from collect import mark

        for p in load(out / f"roots{j}.json"):
            mark(seen, p, True)
    for j in range(2):
        rng = Random(9666000 + j)
        games = [fresh(rng, seen, 8 + 8 * (i % 2)) for i in range(64)]
        for i, (p, b) in enumerate(games):
            idx = j * 64 + i
            q = f"{state(b)} guided {idx} {len(p)} 100"
            native = ask(["work/othello/zero-othello"], q).split()
            test = ask([str(exe)], q.replace("guided", "base") + " 0 2").split()
            assert native == test[:2]
            order = Random(9659000 + idx).sample(roles, len(roles))
            for role in order:
                f = out / f"game-{role}-{idx}.gz"
                if not f.exists():
                    pair = [play(idx, p, b, role, seat) for seat in (0, 1)]
                    write(
                        f, dict(pin=pin, root=list(p), role=role, index=idx, pair=pair)
                    )
                rec = load(f)
                assert (rec["pin"], tuple(rec["root"]), rec["role"], rec["index"]) == (
                    pin,
                    p,
                    role,
                    idx,
                )
                for seat, (line, v, log) in enumerate(rec["pair"]):
                    assert line.startswith(bytes(p).hex()) and len(log) == len(
                        line
                    ) // 2 - len(p)
                    assert int(ask(["work/cup/audit"], "o " + line)) == v * (-1) ** seat
            if i % 8 == 7:
                print(idx + 1, "pairs per arm")
    write(out / "guided-pin.json", dict(pin=pin, budget=budget, parity=128))


if __name__ == "__main__":
    tournament()
