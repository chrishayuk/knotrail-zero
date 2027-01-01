"""Local only. Run the official console against frozen native Zero players."""

import gzip
import json
import re
import select
import sys
import subprocess
from pathlib import Path
from hashlib import sha256

sys.path.insert(0, "foundation/cup")
from events import roles, ask, seed

sys.path.insert(0, "search-study/othello-replay")
from panel import start, apply, options

lab = Path("work/egar")
engine = lab / "selected"
console = engine / "bin"
binary = "Egaroucid_for_Console.out"
commit = "364ca2c94ddcd465090bb4395119aa09ad4d7220"
src = Path("foundation/specialist")
with gzip.open("foundation/cup/results/o.jsonl.gz", "rt") as f:
    roots = json.loads(next(f))["roots"][:32]


def identity():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=engine, text=True).strip()

    assert git("rev-parse", "HEAD") == commit
    resources = {}
    for path in sorted((console / "resources").glob("*")):
        if path.is_file():
            rel = str(path.relative_to(engine))
            assert git("hash-object", rel) == git("rev-parse", "HEAD:" + rel)
            resources[rel] = sha256(path.read_bytes()).hexdigest()
    assert len(resources) == 6
    return dict(
        commit=commit,
        resources=resources,
        executable=sha256((console / binary).read_bytes()).hexdigest(),
    )


def pick(process, b, c):
    line = "".join(b).replace(".", "-")
    print(f"setboard {line} {c}\ngo", file=process.stdin, flush=True)
    if not select.select([process.stdout], [], [], 20)[0]:
        raise TimeoutError("Egaroucid")
    answer = process.stdout.readline().strip().lower()
    assert re.fullmatch("[a-h][1-8]", answer), answer
    return ord(answer[0]) - 97 + 8 * (int(answer[1]) - 1)


def zero(b, side, i, ply, role):
    def bits(c):
        return sum(1 << j for j, t in enumerate(b) if t == c)

    mine, other = bits(side), bits("BW"[side == "B"])
    q = f"{mine} {other} {role} {seed('o',i,ply)} {ply} 100"
    m, n = map(int, ask(["work/othello/zero-othello"], q).split())
    assert n == (0 if role == "direct" else 100)
    return m


def game(process, i, role, seat):
    print("clearcache", file=process.stdin)
    b = start()
    p = list(bytes.fromhex(roots[i]))
    for j, m in enumerate(p):
        apply(b, "BW"[j % 2], m)
    while True:
        side = len(p) % 2
        c = "BW"[side]
        legal = options(b, c)
        if not legal:
            if not options(b, "WB"[side]):
                break
            m = 64
        else:
            m = zero(b, c, i, len(p), role) if seat == side else pick(process, b, c)
            assert m in legal, (m, legal, c, p)
        apply(b, c, m)
        p.append(m)
    line = bytes(p).hex()
    score = (b.count("B") > b.count("W")) - (b.count("B") < b.count("W"))
    assert int(ask(["work/cup/audit"], "o " + line)) == score
    return [i, role, seat, line, score * (-1) ** seat]


if __name__ == "__main__":
    info = identity()
    for level in (1, 3):
        args = [
            "./" + binary,
            "-t",
            "1",
            "-hash",
            "18",
            "-nobook",
            "-q",
            "-l",
            str(level),
        ]
        data = []
        with subprocess.Popen(
            args, cwd=console, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as proc:
            try:
                for i in range(len(roots)):
                    for role in roles:
                        for seat in (0, 1):
                            data.append(game(proc, i, role, seat))
                    if i % 4 == 3:
                        print(level, len(data), flush=True)
            finally:
                if proc.poll() is None:
                    print("quit", file=proc.stdin, flush=True)
                    proc.wait(timeout=10)
        assert proc.returncode == 0
        (lab / f"tier{level}.json").write_text(
            json.dumps(dict(engine=info, args=args, games=data), separators=(",", ":"))
            + "\n"
        )
