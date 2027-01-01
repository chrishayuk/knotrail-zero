"""Replay frozen trajectories and isolate savings with equal clock allowances."""

from ladder import binpath, lab, results, guided, load, write, ask
from world import replay, advance
from learn_adapter import check_load
import subprocess


def build():
    source = binpath.with_name("main.rs").read_text()
    anchor = "    fn witness("
    full = """
    fn full(&self, s:State, seed:u64, ply:u64, current:usize)->(usize,u32) {
        let mut next=current;
        for opponent in 0..6 {
            let rng=Rng::of(985400+opponent as u64,seed,ply);
            let x=self.follow(s,current,opponent,rng.clone());
            let y=self.follow(s,1-current,opponent,rng);
            if x<=0 && y>0 {next=1-current;}
        }
        (next,12)
    }
"""
    source = source.replace(anchor, full + anchor).replace(
        '(_, "retain") =>',
        '(_, "full") => engine.full(s,seed,ply,previous.min(1)),\n            (_, "retain") =>',
    )
    source = source.replace("assert!((1..=10000).contains(&n));", "assert!(n>0);")
    source = source.replace(
        'println!("{m} {n}',
        'let prior=engine.propose(s,ENV.moves(&s).as_slice(),fit); let other=engine.propose(s,ENV.moves(&s).as_slice(),1-fit); println!("{prior} {other} {m} {n}',
    )
    binpath.with_name("account.rs").write_text(source)
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "account.rs",
            "-o",
            "charge",
        ],
        cwd=binpath.parent,
        check=True,
    )


if __name__ == "__main__":
    build()
    for i in range(32):
        check_load()
        rec = load(lab / f"{i}-retain-base-5000.gz")
        dest = lab / f"charge{i}.gz"
        if dest.exists():
            continue
        output = []
        for seat, (line, v, log) in enumerate(rec["pair"]):
            path = bytes.fromhex(line)
            prev = 2
            b = replay("o", rec["root"])
            tests = []
            for ply, row in enumerate(log, len(rec["root"])):
                n, t, fit, lines, probe = row
                if lines:
                    assert ply % 2 == seat

                    def run(kind, budget):
                        q = f"{guided.state(b)} {kind} {511234000 + i * 1000 + ply} {ply} {n} {budget} {prev}"
                        prior, other, m, count, spent, k, lens, cost = ask(
                            [str(binpath.with_name("charge"))], q
                        ).split()
                        assert int(k) == fit and int(lens) == (
                            lines if kind == "retain" else 12
                        )
                        if not budget:
                            assert int(m) == path[ply] and int(count) == n
                        return [
                            int(prior),
                            int(other),
                            int(m),
                            int(count),
                            float(spent),
                            float(cost),
                        ]

                    replayed = run("retain", 0)
                    timed = {}
                    if not tests:
                        roles = ["retain", "full"]
                        if (i + seat) % 2:
                            roles.reverse()
                        timed = {r: run(r, 5000) for r in roles}
                        assert timed["retain"][:2] == timed["full"][:2] == replayed[:2]
                    tests.append([ply, prev, fit, replayed, timed])
                    prev = fit
                b = advance("o", b, path[ply])
            output.append(tests)
        write(dest, output)
    write(results / "charge.gz", [load(lab / f"charge{i}.gz") for i in range(32)])
