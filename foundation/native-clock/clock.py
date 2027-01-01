"""Zero Foundation clock extension. Run in a pinned, isolated scratch directory."""

import argparse, fcntl, hashlib, json, math, os, statistics, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
ROLES = ("guided", "uct")
CLOCKS = (1000, 100, 500, 250)
ROOTS = Path("starts.txt").read_text().splitlines()
assert len(set(ROOTS)) == len(ROOTS) == 512
DATA = Path("pairs")
DATA.mkdir(exist_ok=True)


def lock(name):
    f = open(name, "a")
    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return f


def atomic(path, value):
    tmp = path.with_suffix(".part")
    with open(tmp, "w") as f:
        json.dump(value, f, separators=(",", ":"), allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def verify():
    manifest = Path("inputs.sha256").read_bytes()
    for line in manifest.decode().splitlines():
        sha, name = line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest() != sha:
            raise ValueError(name)
    return hashlib.sha256(manifest).hexdigest()


def filename(i, t, r):
    return DATA / f"{i:03}-{t}-{r}.json"


def request(p, query):
    print(query, file=p.stdin, flush=True)
    line = p.stdout.readline()
    if not line:
        raise RuntimeError(query)
    return line.split()


def outcome(path):
    # Mover-relative bit boards. The independent referee uses a 2D array.
    a = b = 0
    for i, m in enumerate(map(int, path)):
        assert 0 <= m < 7
        mask = ((a | b) + (1 << (7 * m))) & (63 << (7 * m))
        assert mask
        a, b = b, a | mask
        for d in (1, 6, 7, 8):
            x = b & (b >> d)
            if x & (x >> (2 * d)):
                assert i == len(path) - 1
                return (-1) ** i
    return 0 if len(path) == 42 else None


def play(i, t, r, seat, zero, arena):
    path = ROOTS[i]
    credits = [0, 0]
    log = []
    while (score := outcome(path)) is None:
        side = len(path) % 2
        credits[side] += 1000 * t
        us = max(1, round(credits[side]))
        if side == seat:
            seed = 4631001000000 + i * 1000 + len(path)
            reply = request(zero, f"{1 if r=='guided' else 3} 0 {us} {seed} {path}")
        else:
            reply = request(arena, f"0 {us} {path}")
        move, n, cpu = reply
        assert len(move) == 1 and move in "0123456"
        credits[side] -= float(cpu)
        log.append([int(n), float(cpu)])
        path += move
    return [path, score * (-1) ** seat, log]


def check(i, t, pair, ref):
    assert len(pair) == 2
    for seat, (path, v, trace) in enumerate(pair):
        assert path.startswith(ROOTS[i]) and len(trace) == len(path) - 6
        assert outcome(path) == v * (-1) ** seat
        assert request(ref, "c " + path) == [str(v * (-1) ** seat)]
        for n, cpu in trace:
            assert n >= 1 and math.isfinite(cpu) and cpu > 0


def open_engine(name):
    return subprocess.Popen(
        [name], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    )


def run(shard):
    held = lock(f"worker{shard}.lock")
    stamp = verify()
    with open_engine("./cup-c4") as zero, open_engine(
        "./work/iii/external"
    ) as arena, open_engine("./audit") as ref:
        request(zero, "1 100 0 17 102264")
        request(arena, "100 0 102264")
        for i in range(shard, 512, 2):
            for j in range(4):
                t = CLOCKS[(i + j) % 4]
                for r in ROLES[:: (-1) ** (i + j)]:
                    if Path("PAUSE").exists():
                        return
                    dest = filename(i, t, r)
                    if dest.exists():
                        data = json.loads(dest.read_text())
                        assert data[:4] == [stamp, i, t, r]
                        check(i, t, data[4], ref)
                        continue
                    pair = [play(i, t, r, seat, zero, arena) for seat in (0, 1)]
                    check(i, t, pair, ref)
                    atomic(dest, [stamp, i, t, r, pair])
                    print("verified", dest, flush=True)
    held.close()
    with open("final.lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        if len(list(DATA.glob("*.json"))) == 4096:
            finish()


def estimates(xs):
    m = statistics.mean(xs)
    radius = 1.96 * statistics.stdev(xs) / math.sqrt(len(xs))
    return [m, m - radius, m + radius]


def finish():
    stamp = verify()
    results = {}
    with open_engine("./audit") as ref:
        for t in sorted(CLOCKS):
            scores = []
            row = {}
            for r in ROLES:
                wdl = []
                y = []
                work = [[], []]
                for i in range(512):
                    data = json.loads(filename(i, t, r).read_text())
                    assert data[:4] == [stamp, i, t, r]
                    pair = data[4]
                    check(i, t, pair, ref)
                    for seat, (_, v, trace) in enumerate(pair):
                        wdl.append(v)
                        for side in range(2):
                            work[side].extend(trace[seat ^ side :: 2])
                    y.append(sum(wdl[-2:]))
                scores.append([[str(i), z] for i, z in enumerate(y)])
                row[r] = dict(
                    wdl=[wdl.count(k) for k in (1, 0, -1)],
                    score_95=estimates([50 + 25 * x for x in y]),
                    mean_sims_us=[
                        [statistics.mean(col) for col in zip(*a)] for a in work
                    ],
                )
            delta = [25 * (a[1] - b[1]) for a, b in zip(*scores, strict=True)]
            q = json.loads(
                subprocess.check_output(
                    ["./qualify", "qualify"], text=True, input=json.dumps(scores[::-1])
                )
            )
            assert 25 * q["net"] == sum(delta)
            row.update(guided_minus_uct_95=estimates(delta), paired=q)
            results[t] = row
    atomic(Path("results.json"), results)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("task", choices=("0", "1", "status", "finish"))
    arg = p.parse_args().task
    if arg == "status":
        verify()
        for t in sorted(CLOCKS):
            print(
                t,
                "ms, verified games",
                {r: 2 * len(list(DATA.glob(f"*-{t}-{r}.json"))) for r in ROLES},
            )
    elif arg == "finish":
        finish()
    else:
        run(int(arg))
