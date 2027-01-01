"""Seeded games generated with independent array rules. Rust supplies decisions."""

from pathlib import Path
import json
import subprocess
import random
from collections import Counter

p = Path(__file__).resolve().parent


def flips(b, c, i):
    if b[i] != ".":
        return []
    result = []
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            x, y = i % 8 + dx, i // 8 + dy
            ray = []
            while 0 <= x < 8 and 0 <= y < 8:
                j = x + y * 8
                if b[j] == ".":
                    break
                if b[j] == c:
                    result.extend(ray)
                    break
                ray.append(j)
                x += dx
                y += dy
    return result


def boards():
    rng = random.Random(93030051)
    seen = set()
    while True:
        b = list("." * 27 + "WB......BW" + "." * 27)
        for t in range(124):
            c = "BW"[t % 2]
            moves = [i for i in range(64) if flips(b, c, i)]
            over = not moves and not any(flips(b, "WB"[t % 2], i) for i in range(64))
            move = None if over else rng.choice(moves) if moves else 64
            key = ("".join(b), c)
            if move is not None and move != 64:
                for i in flips(b, c, move) + [move]:
                    b[i] = c
            if key not in seen:
                seen.add(key)
                yield dict(board=key[0], turn=c, ply=t), moves, move, "".join(b)
            if over:
                break


def main():
    samples = []
    sizes = Counter()
    stream = boards()
    for i in range(3072):
        pos, legal, move, after = next(stream)
        seed = 3193100 + i
        simulations = [1, 30, 100, 300][i % 4]
        samples.append(
            dict(
                pos=pos,
                seed=seed,
                simulations=simulations,
                legal=legal,
                move=move,
                after=after,
            )
        )
        sizes["terminal" if move is None else "pass" if move == 64 else "choice"] += 1

    def encode(s):
        pos = s["pos"]
        mine = sum(1 << j for j, c in enumerate(pos["board"]) if c == pos["turn"])
        theirs = sum(
            1 << j for j, c in enumerate(pos["board"]) if c not in (".", pos["turn"])
        )
        return "".join(
            f"{mine} {theirs} {i} {s['seed']} {pos['ply']} {s['simulations'] if i in [4, 5, 7, 10] else 0} 0 0\n"
            for i in range(11)
        )

    for i in range(0, len(samples), 96):
        chunk = samples[i : i + 96]
        log = subprocess.check_output(
            [p / "local/native"], input="".join(map(encode, chunk)), text=True
        )
        lines = iter(log.splitlines())
        for s in chunk:
            ans = [json.loads(next(lines)) for _ in range(11)]
            s["moves"] = [a["move"] for a in ans]
            s["visits"] = [
                [x["visits"] for x in a["candidates"]] for a in ans if a["simulations"]
            ]
        assert not list(lines)
    assert sizes["pass"] and sizes["terminal"]
    (p / "local/parity.json").write_text(json.dumps(samples, separators=(",", ":")))
    subset = samples[:24] + [
        next(s for s in samples if s["move"] == m) for m in (64, None)
    ]
    (p / "v1/data/checks.json").write_text(json.dumps(subset, separators=(",", ":")))
    print(sizes, len(samples) * 11, flush=True)


if __name__ == "__main__":
    main()
