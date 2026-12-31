from discs import *
import shutil

folder = Y / "clock"
exe = folder / "play"


def build():
    folder.mkdir(exist_ok=True)
    path = Path("work/depth")
    f = read(P / "references.json")["fits"][0]
    write_native(Y / "rc.txt", f["16"]["rules"])
    assert (
        hashlib.sha256((Y / "rc.txt").read_bytes()).hexdigest()
        == f["16"]["native_sha256"]
    )
    code = (path / "othello.rs").read_text().split("fn main()")[0]
    for x in (
        "game",
        "model",
        "dump",
        "channels",
        "policy",
        "relations",
        "rng",
        "constants",
        "blend",
    ):
        shutil.copyfile(path / (x + ".rs"), folder / (x + ".rs"))
    clock = Path("search-study/twin/othello.rs").read_text()
    code += clock[clock.index("fn cpu()") : clock.index("fn ab(")]
    code += "\nstatic RC:&[(u32,&[f64])]=&["
    for row in (Y / "rc.txt").read_text().splitlines():
        n, k, *terms = row.split()
        assert int(k) * 3 == len(terms)
        code += f"({n},&[" + ",".join(str(float(z)) for z in terms) + "]),"
    code += "];\n" + (Q / "clock.rs").read_text()
    (folder / "main.rs").write_text(code)
    src = (path / "mcts.rs").read_text()
    for a, b in [
        (
            "moves.m[self.rng.below(moves.n as usize)]",
            "if crate::MODE.get()==4 && crate::late(s) && moves.n>1 {crate::proposal(s)}else{moves.m[self.rng.below(moves.n as usize)]}",
        ),
        (
            "let prior=crate::PICK.get(); let guided = (at==0 && prior < 64)",
            """let node=&self.nodes[at as usize];
 let inner=crate::MODE.get()==3 && at>0 && crate::late(node.state) && node.edges.len()>1;
 let prior=if inner && node.edges[0].prior==0.0 {crate::proposal(node.state)}else{crate::PICK.get()};
 let guided = inner || (at==0 && prior < 64)""",
        ),
        ("if at==0 && prior<64 {", "if inner || (at==0 && prior<64) {"),
        (
            "let edges=&mut self.nodes[0].edges;",
            "let edges=&mut self.nodes[at as usize].edges;",
        ),
    ]:
        assert src.count(a) == 1, a
        src = src.replace(a, b)
    (folder / "mcts.rs").write_text(src)
    subprocess.run(
        ["rustc", "--edition=2021", "-O", "-Ccodegen-units=1", "main.rs", "-o", "play"],
        check=True,
        cwd=folder,
    )
    save(
        Z / "clock.json",
        {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.glob("*.rs")
        },
    )


def query(proc, *args):
    print(*args, file=proc.stdin, flush=True)
    return proc.stdout.readline().split()


def probe(proc):
    official = subprocess.Popen(
        ["work/othello/zero-othello"], text=True, stdin=-1, stdout=-1
    )
    rc = frozen(0)
    n = 0
    for i, p in enumerate(read(Z / "guided.gz") + read(Z / "o-train0.gz")["check"]):
        s = replay(p)
        if len(moves(s)) < 2:
            continue
        ply = len(p) // 2
        ref = query(official, *s, "guided", i, ply, 100)
        assert ref[:2] == query(proc, *s, 0, i, ply, 0, 100)[:2], (ref, s)
        assert int(query(proc, *s, 6, i, ply, 0, 0)[0]) == pick(s, rc)
        n += 1
    official.stdin.close()
    assert official.wait() == 0
    print("parity", n, flush=True)


def match(proc, p, i, seat, arm, budget, repeat=None):
    s = replay(p)
    trace = []
    log = []
    debt = [0, 0]
    while ms := moves(s):
        side = len(trace) % 2
        ply = len(p) // 2 + len(trace)
        mode = arm if side == seat else 0
        if ms == (64,):
            m = 64
            record = [0, 0, 0.0]
        else:
            count = 0 if repeat is None else repeat[2][len(trace)][0]
            us = max(1, round(budget - debt[side]))
            a, n, k, t = query(proc, *s, mode, 973800 + i, ply, us, count)
            m = int(a)
            record = [int(n), int(k), float(t)]
            if repeat is not None:
                assert record[:2] == repeat[2][len(trace)][:2]
            debt[side] = max(0, debt[side] + float(t) - budget)
        assert m in ms
        log.append(record)
        trace.append(m)
        s = play(s, m)
    result = [bytes(trace).hex(), sign(margin(s)) * (-1) ** (len(trace) + seat), log]
    if repeat is not None:
        assert result[:2] == repeat[:2]
    return result


def run():
    build()
    proc = subprocess.Popen([exe], text=True, stdin=-1, stdout=-1)
    probe(proc)
    starts = read(Z / "guided.gz")
    try:
        for j, us in enumerate([2000, 5000]):
            for idx in range(0, 64, 8):
                guard()
                dest = Z / f"g-{us}-{idx}.gz"
                if dest.exists():
                    continue
                records = []
                for i in range(j * 64 + idx, j * 64 + idx + 8):
                    p = starts[i]
                    order = Random(973900 + i).sample(range(1, 7), 6)
                    games = {
                        a: [match(proc, p, i, seat, a, us) for seat in range(2)]
                        for a in order
                    }
                    if i % 8 == 0:
                        for a, v in games.items():
                            for seat, r in enumerate(v):
                                match(proc, p, i, seat, a, us, r)
                    records.append([p, order, games])
                save(dest, records)
                print(us, idx, flush=True)
    finally:
        proc.stdin.close()
        assert proc.wait() == 0


if __name__ == "__main__":
    run()
