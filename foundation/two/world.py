"""Game-specific evidence adapter. No assessment solver is imported."""

from pathlib import Path
from functools import lru_cache
from random import Random
import gzip, json, hashlib, runpy, subprocess, sys, shutil

sys.path[:0] = ["foundation/cup", "search-study/othello-replay", "neural"]
from events import ask
from player import position, play, result, legal
from panel import start, apply, options

lab = Path("work/f2")
lab.mkdir(exist_ok=True, parents=True)
names = {"c": "ConnectFour", "o": "Othello"}


def build():
    src = Path("work/othello")
    out = lab / "fit0"
    out.mkdir(exist_ok=True)
    for f in src.glob("*.rs"):
        shutil.copyfile(f, out / f.name)
    main = out / "main.rs"
    text = main.read_text()
    assert text.count("self.propose(s, ms, 1)") == 1
    main.write_text(text.replace("self.propose(s, ms, 1)", "self.propose(s, ms, 0)"))
    subprocess.run(
        ["rustc", "--edition=2021", "-O", "main.rs", "-o", "vote"], cwd=out, check=True
    )


def write(p, obj):
    data = json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()
    if p.suffix == ".gz":
        data = gzip.compress(data, mtime=0)
    if p.exists():
        assert p.read_bytes() == data, p
    else:
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(data)
        tmp.replace(p)


def load(p):
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def new(g):
    return (0, 0) if g == "c" else "".join(start())


@lru_cache(60000)
def moves(g, b):
    if g == "c":
        return tuple(legal(b)) if result(b) is None else ()
    opts = options(b, "B")
    return tuple(opts) if opts else ((64,) if options(b, "W") else ())


swap = str.maketrans("BW", "WB")


def advance(g, b, a):
    if g == "c":
        return play(b, a)
    cells = list(b)
    apply(cells, "B", a)
    return "".join(cells).translate(swap)


def outcome(g, b):
    if g == "c":
        return result(b)
    return (b.count("B") > b.count("W")) - (b.count("B") < b.count("W"))


def key(g, b):
    if g == "c":
        mirrored = tuple(
            sum(((bits >> (7 * i)) & 127) << (7 * (6 - i)) for i in range(7))
            for bits in b
        )
        return str(min(b, mirrored))
    versions = []
    for _ in range(4):
        versions.extend([b, "".join(b[i ^ 7] for i in range(64))])
        b = "".join(b[8 * (i % 8) + 7 - i // 8] for i in range(64))
    return min(versions)


def exclusions(g):
    with gzip.open(f"foundation/cup/results/{g}.jsonl.gz", "rt") as f:
        starts = json.loads(next(f))["roots"]
    if g == "c":
        d = runpy.run_path("scripts/crossover-reserve.py")
        seen = {key(g, position(s)) for s in starts + d["held"]}
        blocked = {key(g, position(s[:6])) for s in starts + d["held"]}
        return seen, blocked
    roots = [bytes.fromhex(s) for s in starts]
    roots.extend(
        bytes.fromhex(json.loads(line)[0])
        for line in Path("foundation/cup/results/endgames.jsonl")
        .read_text()
        .splitlines()
    )
    return {key(g, replay(g, s)) for s in roots}, set()


def replay(g, path):
    b = new(g)
    for a in path:
        assert a in moves(g, b)
        b = advance(g, b, a)
    return b


def sample(g, rng, seen, blocked, mode):
    while True:
        steps = (
            (36 if g == "c" else 54)
            if mode == "end"
            else (rng.randrange(7, 31 if g == "c" else 53) if mode == "teach" else mode)
        )
        b = new(g)
        path = ()
        good = True
        for j in range(steps):
            opts = moves(g, b)
            if not opts or opts == (64,):
                good = False
                break
            if mode == "end" and g == "c":
                opts = [a for a in opts if result(play(b, a)) is None]
                if not opts:
                    good = False
                    break
            a = rng.choice(opts)
            path += (a,)
            b = advance(g, b, a)
            if g == "c" and j == 5 and key(g, b) in blocked:
                good = False
                break
        if good and len(moves(g, b)) >= 2 and key(g, b) not in seen:
            return path, b


def choose(g, b, path, which, seed=1):
    if moves(g, b) == (64,):
        return 64
    if g == "c":
        line = "".join(map(str, path))
        if which == 1:
            cmd = [
                "target/release/examples/challenge",
                "results/championship/direct.model",
                "0",
                "0",
            ]
            q = f"1 {line}"
        else:
            cmd = ["championship2/target/release/cup-c4"]
            q = f"{0 if which==0 else 3} {0 if which==0 else 100} 0 {seed} {line}"
    else:
        mine, theirs = [sum(1 << i for i, c in enumerate(b) if c == t) for t in "BW"]
        cmd = ["work/f2/fit0/vote" if which == 1 else "work/othello/zero-othello"]
        q = f"{mine} {theirs} {'uct' if which==2 else 'direct'} {seed} {len(path)} 100"
    action = int(ask(cmd, q).split()[0])
    assert action in moves(g, b)
    return action


def context(g, b, path, actions):
    w, h = (7, 6) if g == "c" else (8, 8)

    def cell(x, y):
        if not (0 <= x < w and 0 <= y < h):
            return 3
        if g == "o":
            return ".BW".index(b[y * 8 + x])
        return sum((j + 1) * ((q >> (7 * x + y)) & 1) for j, q in enumerate(b))

    row = [len(path), len(moves(g, b)), int(path[-1] if path else -1)]
    for a in actions:
        x, y = (
            (a, next(i for i in range(h) if not cell(a, i)))
            if g == "c"
            else (a % 8, a // 8)
        )
        local = [
            cell(x + i, y + j) for i in range(-1, 2) for j in range(-1, 2) if i or j
        ]
        row.extend([x, y] + [local.count(v) for v in range(4)])
    return row


def continuation(g, b, path, move, k, seed):
    rng = Random(seed)
    b = advance(g, b, move)
    path += (move,)
    side = -1
    while opts := moves(g, b):
        m = choose(g, b, path, k) if k < 2 else rng.choice(opts)
        path += (m,)
        b = advance(g, b, m)
        side *= -1
    return side * outcome(g, b)


def teach(g, rng, count, seen, blocked, source):
    rows = []
    while len(rows) < count:
        path, b = sample(g, rng, seen, blocked, "teach")
        a = [choose(g, b, path, k) for k in (0, 1)]
        if a[0] == a[1]:
            continue
        seen.add(key(g, b))
        y = []
        for k in range(6):
            seed = rng.getrandbits(63)
            y.extend(continuation(g, b, path, m, k, seed) for m in a)
        rows.append(
            dict(
                id=bytes(path).hex(),
                actions=a,
                features=context(g, b, path, a),
                outcomes=y,
            )
        )
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    return dict(game=names[g], source=f"{source}@{digest}", rows=rows)


def evidence(g):
    seen, blocked = exclusions(g)
    for j in range(3):
        seed = 813000 + 3 * (g == "o") + j
        f = lab / f"{g}{j}.gz"
        if not f.exists():
            rng = Random(seed)
            panels = {
                name: teach(g, rng, n, seen, blocked, f"{seed}/{name}")
                for name, n in [("discovery", 192), ("qualification", 128)]
            }
            write(f, panels)
        else:
            for p in load(f).values():
                for r in p["rows"]:
                    ident = key(g, replay(g, bytes.fromhex(r["id"])))
                    assert ident not in seen
                    seen.add(ident)
        print("Evidence", f, flush=True)
    return seen, blocked


if __name__ == "__main__":
    build()
    for game in names:
        evidence(game)
