"""Fixed calibration pilot. No player selection, parameter changes or fitting."""

from pathlib import Path
import random
import sys
import subprocess
import json
import hashlib
from parity import flips

p = Path(__file__).resolve().parent
v = p / "v1/data"
cache = p / "local"
names = "random early persistence value guided champion graph uct direct0 consensus leaf".split()
opps = ["random", "30", "100", "300", "1000", "edax1", "edax3", "net"]


def options(b, turn):
    return [j for j in range(64) if flips(b, turn, j)]


def apply(b, turn, m):
    if m == 64:
        assert not options(b, turn) and options(b, "W" if turn == "B" else "B")
        return
    captures = flips(b, turn, m)
    assert captures, m
    for a in [m] + captures:
        b[a] = turn


def start():
    return list("." * 27 + "WB......BW" + "." * 27)


def openings():
    rng = random.Random(44177902)
    seen = set()
    for i in range(24):
        while True:
            b = start()
            path = []
            for t in range(16 + 8 * (i % 2)):
                side = "BW"[t % 2]
                ms = options(b, side)
                if not ms:
                    break
                path.append(rng.choice(ms))
                apply(b, side, path[-1])
            else:
                if tuple(b) not in seen and options(b, "B"):
                    seen.add(tuple(b))
                    yield b, bytes(path)
                    break


class Oracle:
    def __init__(self):
        self.proc = subprocess.Popen(
            [p / "local/native"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )

    def ask(self, b, c, player, seed, ply, n=100):
        x = y = 0
        for i, vv in enumerate(b):
            if vv == c:
                x |= 1 << i
            elif vv != ".":
                y |= 1 << i
        print(
            x,
            y,
            names.index(player),
            seed,
            ply,
            n,
            0,
            0,
            file=self.proc.stdin,
            flush=True,
        )
        return json.loads(self.proc.stdout.readline())["move"]

    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait() == 0


def matches(opp, source, openings):
    ext = None
    if opp in ("edax1", "edax3", "net"):
        sys.path.insert(0, "search-study/twin")
        from rivals import Edax, neural

        if opp.startswith("edax"):
            ext = Edax(int(opp[-1]))
    try:
        for j, (board, prefix) in enumerate(openings):
            for seat in range(2):
                seed = 44178100 + j * 2 + seat
                for name in names:
                    b = board.copy()
                    path = prefix
                    for t in range(120):
                        c = "BW"[t % 2]
                        moves = options(b, c)
                        if not moves:
                            if not options(b, "WB"[t % 2]):
                                break
                            m = 64
                        elif t % 2 == seat:
                            m = source.ask(b, c, name, seed, t)
                        elif ext:
                            m = ext.choose(path)
                        elif opp == "net":
                            bd = {
                                i: 1 if q == "B" else -1
                                for i, q in enumerate(b)
                                if q != "."
                            }
                            m = int(neural([(bd, 1 if c == "B" else -1, moves)])[0])
                        else:
                            m = source.ask(
                                b,
                                c,
                                "random" if opp == "random" else "uct",
                                seed + 9000,
                                t,
                                int(opp) if opp != "random" else 0,
                            )
                        assert m == 64 or m in moves
                        apply(b, c, m)
                        path += bytes([m])
                    else:
                        raise ValueError("Too many turns")
                    margin = (b.count("B") - b.count("W")) * (-1) ** seat
                    yield [name, j, seat, 1 + (margin > 0) - (margin < 0), path.hex()]
    finally:
        if ext:
            ext.close()


def measure():
    source = Oracle()
    roots = list(openings())
    fingerprint = hashlib.sha256((p / "v1/othello.wasm").read_bytes()).hexdigest()
    raw = {}
    try:
        for opponent in opps:
            f = cache / f"panel-{fingerprint[:12]}-{opponent}.json"
            if not f.exists():
                result = list(matches(opponent, source, roots))
                f.write_text(json.dumps(result, separators=(",", ":")) + "\n")
            raw[opponent] = json.loads(f.read_text())
            print(opponent, len(raw[opponent]), flush=True)
        solved = []
        for i, (prefix, _, values) in enumerate(
            json.loads((cache / "exam.json").read_text())
        ):
            b = start()
            for t, m in enumerate(bytes.fromhex(prefix)):
                apply(b, "BW"[t % 2], m)
            c = "BW"[(len(prefix) // 2) % 2]
            played = [source.ask(b, c, name, 698000 + i, 0) for name in names]
            solved.append([prefix, values, played])
    finally:
        source.close()
    # A separate output, never substituted into the historical table.
    facts = dict(
        engine=fingerprint,
        players=names,
        starts=[a.hex() for _, a in roots],
        games=raw,
        exam=solved,
    )

    (cache / "replica.json").write_text(json.dumps(facts, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    measure()
