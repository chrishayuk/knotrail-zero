"""Closed training process. Only autonomous positions and Zero judgements."""

from shared import *
from collections import Counter
import resource, math

mask = ct.CDLL(str(H / "mask.lib")).mask
mask.argtypes = [ct.c_char_p]
mask.restype = ct.c_int
N = 3072
arms = ["guided", "same", "ten", "deep"]


def cpu():
    return sum(
        r.ru_utime + r.ru_stime
        for r in (
            resource.getrusage(resource.RUSAGE_SELF),
            resource.getrusage(resource.RUSAGE_CHILDREN),
        )
    )


def generate(h):
    rng = Random(1001500 + h)
    seen = set()
    with player(V / "museum", (V / "pin").read_text()) as (act, _, _):
        while True:
            p = "".join(str(rng.randrange(7)) for _ in range(6))
            if group(p) % 2:
                continue
            step = 6 + rng.randrange(7)
            while len(p) < 40:
                m = mask(p.encode())
                if m < 0 or m & 128:
                    break
                choices = [i for i in range(7) if m >> i & 1]
                a = act(p, None)
                if len(p) >= step and len(choices) >= 2 and group(p) not in seen:
                    seen.add(group(p))
                    yield [p, a, choices]
                    step = len(p) + 1 + rng.randrange(3)
                p += str(a if rng.random() < 0.63 else rng.choice(choices))


def guided(ask, sample, stats):
    line, old, options = sample

    def query(n, p):
        data = ask(f"{n} {p}")
        rows = {
            int(a): (int(k), float(q))
            for a, k, q in zip(data[1::3], data[2::3], data[3::3])
        }
        assert sum(k for k, q in rows.values()) == n - 1
        stats["simulations"] += n
        return int(data[0]), rows

    leader, rows = query(256, line)
    visits = sorted((rows[m][0] for m in options), reverse=True)
    again = leader != old or visits[0] - visits[1] < 48
    stats["repeat"] += int(again)
    stats["disagree"] += int(leader != old)
    stats["offers"] += len(options)
    if again:
        alt, repeated = query(512, "".join(str(6 - int(c)) for c in line))
        stats["reversal"] += int(leader != 6 - alt)
    soft = {}
    for a in options:
        n, q = rows[a]
        if again:
            k, v = repeated[6 - a]
            q = (q * n + v * k) / max(1, n + k)
            n += k
        if n < 8:
            child, reply = query(24, line + str(a))
            q = -reply[child][1]
            stats["forced"] += 1
        vote = (int(leader == a) + int(again and 6 - alt == a)) / (1 + int(again))
        soft[a] = 0.60 * q + 0.09 * math.log((n + 3) / (visits[0] + 3)) + 0.10 * vote
    top = max(soft.values())
    good = [a for a in options if top - soft[a] <= 0.05]
    stats["ties"] += len(good) > 1
    return [
        -3000 if a not in options else 0 if a in good else -round(155 * (top - soft[a]))
        for a in range(7)
    ]


def training(h):
    receipt = O / f"fit{h}.gz"
    expected = read(receipt) if receipt.exists() else {}
    pool = []
    stream = generate(h)
    measured = {"pool": 0}

    def fill(n):
        t = cpu()
        while len(pool) < n:
            pool.append(next(stream))
        measured["pool"] += cpu() - t

    info = {}

    def fit(name, tape, cost):
        data = "".join(p + " " + " ".join(map(str, z)) + "\n" for p, z in tape).encode()
        t = cpu()
        res = subprocess.run(
            [U / "train", str(len(tape)), "3", "220", "6", str(h + 1), "0"],
            input=data,
            capture_output=True,
            check=True,
        )
        measured[name] = [cost, cpu() - t]
        assert len(res.stdout.splitlines()) == 221
        (H / f"{name}{h}.txt").write_bytes(res.stdout)
        info[name] = dict(
            n=len(tape),
            labels=hashlib.sha256(data).hexdigest(),
            trees=hashlib.sha256(res.stdout).hexdigest(),
        )
        print(h, name, len(tape), measured[name], flush=True)

    fill(N)
    stats = Counter()
    t = cpu()
    with pipe([H / "guide"]) as ask:
        x = []
        for j, row in enumerate(pool):
            if j % 128 == 0:
                check()
            x.append((row[0], guided(ask, row, stats)))
    fit("guided", x, cpu() - t)
    target = sum(measured["guided"])
    for name, d in [("ten", 10), ("deep", 12)]:
        count = expected.get(name, {}).get("n")
        tape = []
        used = 0
        while True:
            check()
            n = len(tape)
            if count is not None:
                if n >= count:
                    break
            elif (
                n >= 512
                and (n >= N or d == 12)
                and (
                    used + measured["guided"][1] * (n / N) ** 0.72 >= target
                    or n >= 16384
                )
            ):
                break
            fill(n + 128)
            t = cpu()
            with pipe([H / "search"]) as ask:
                for p, _, opts in pool[n : n + 128]:
                    *z, nodes, us = map(int, ask(f"{d} 0 {p}"))
                    assert opts == [a for a, v in enumerate(z) if v != -3000]
                    tape.append((p, z))
            used += cpu() - t
            if len(tape) == N and d == 10:
                fit("same", tape, used)
        fit(name, tape, used)
    stream.close()
    info["pool"] = digest(pool)
    info["guided_observations"] = dict(stats)
    info["origins"] = sorted(set(str(group(s[:6])) for s, _, _ in pool))
    write(receipt, info)
    if not expected:
        write(O / f"cost{h}.json", measured)
    write(H / f"pool{h}.gz", pool)
    print("finished", h, stats, flush=True)


if __name__ == "__main__":
    for h in map(int, sys.argv[2:] or range(6)):
        if not (H / f"pool{h}.gz").exists():
            training(h)
