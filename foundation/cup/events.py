"""Fixed schedules, two colours per checkpoint, clocks measured inside engines."""
import atexit
import hashlib
import json
import subprocess
from pathlib import Path

raw = Path("work/cup/raw")
raw.mkdir(parents=True, exist_ok=True)
roles = ("direct", "guided", "champion")
processes = {}


def ask(program, query, cwd=None):
    key = tuple(program)
    if key not in processes:
        processes[key] = subprocess.Popen(
            program, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    p = processes[key]
    print(query, file=p.stdin, flush=True)
    reply = p.stdout.readline()
    assert reply, (key, query)
    return reply.strip()


@atexit.register
def close():
    for p in processes.values():
        p.stdin.close()
        p.wait(timeout=5)


def schedule(g):
    if g == "c":
        for role in (*roles[1:], "uct"):
            yield role, "arena", 0, 25000, 128
        for role in roles[1:]:
            yield role, "arena", 100, 0, 128
        yield "direct", "arena", 0, 0, 512
    else:
        for role in roles[1:]:
            yield role, "uct", 0, 5000, 128
        for rival, n in [("azg", 256), ("edax1", 256), ("edax3", 128)]:
            for role in roles:
                yield role, rival, 0, 0, n
    for budget, n in zip((100, 10000, 3000, 1000, 300, 30), (512,32,64,128,256,128)):
        for role in roles:
            yield role, "uct", budget, 0, n
    for k, role in enumerate(roles):
        for opponent in roles[k+1:]:
            yield role, opponent, 0, 0, 128
        for opponent in (["old-"+role] if g=="c" else ["early","persistence"]):
            yield role, opponent, 0, 0, 128


def seed(g, i, ply):
    return (4631001 + (g=="o")) * 1000000 + i * 1000 + ply


def run(g, roots, game):
    assert len(roots)==len(set(roots))==512
    meta = raw / (g+".json")
    digest = hashlib.sha256()
    for f in ("PROTOCOL.md","events.py",g+".py","c4.rs" if g=="c" else "ometer.py"):
        digest.update(Path("foundation/cup", f).read_bytes())
    frozen = json.dumps(dict(roots=roots,sha=digest.hexdigest(),events=list(schedule(g))))
    if meta.exists():
        assert meta.read_text()==frozen
    else:
        meta.write_text(frozen)
    for a,b,n,us,count in schedule(g):
        name = f"{g}-{a}-{b}-{n}-{us}"
        folder = raw / name
        folder.mkdir(exist_ok=True)
        print(name, count, flush=True)
        for i in range(count):
            path = folder / str(i)
            if not path.exists():
                pair = [game(i,roots[i],a,b,n,us,k) for k in (0,1)]
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(pair,separators=(',',':')))
                tmp.replace(path)
            if i%32==31:
                print(name,i+1,flush=True)
