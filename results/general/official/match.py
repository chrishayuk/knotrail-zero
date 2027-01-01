"""The match of PROTOCOL.md. draw | freeze PLAYER BINARY | play SHARDS | report"""
import csv, gzip, hashlib, json, random, runpy, subprocess, sys, multiprocessing as mp
from pathlib import Path
from statistics import mean, stdev
sys.path[:0] = ["foundation/cup", "neural", "results/general"]
HERE, LAB = Path("results/general/official"), Path("work/general/official")
PAIRS, SEED, PARTS = 2048, 20270101, 64
# The first is the match. The others say what it is worth.
EVENTS = [("player", "arena"), ("player", "arena-checked"), ("before", "arena")]


def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def draw():
    """Eight random legal stones each. Needs the local records of earlier studies, to keep away from them."""
    sys.path[:0] = ["foundation/disagree"]
    sys.argv[1:] = ["c"]  # those modules read the game from here
    import c, frame
    reserve = runpy.run_path("scripts/crossover-reserve.py")
    key, group = reserve["key"], frame.group
    past, _ = frame.frame()
    exposed, held = {group(p) for p in past}, {group(p) for p in past[1340:2940]}
    roots = {key(s) for s in c.panel()} | set(runpy.run_path("championship2/openings.py")["seen"])
    used = {key(s) for s in reserve["held"]}
    for f in Path("work/arena").glob("*.json"):  # all games of development
        try:
            used |= {key(g[0][:8]) for _, _, p in json.loads(f.read_text()) for g in p}
        except (ValueError, TypeError, IndexError):
            continue
    rng, out = random.Random(SEED), []
    while len(out) < PAIRS:
        s = "".join(str(rng.randrange(7)) for _ in range(8))
        if not reserve["valid"](s) or key(s) in used or key(s[:6]) in roots:
            continue
        g = group(s[:6])
        if g % 2 and (g not in exposed or g in held):  # set aside by Foundation
            continue
        used.add(key(s)); out.append(s)
    assert not (HERE / "openings.txt").exists()
    (HERE / "openings.txt").write_text("\n".join(out) + "\n")


def files():
    return [HERE / "match.py", HERE / "PROTOCOL.md", HERE / "openings.txt", HERE / "met.txt", HERE / "player.mind", HERE / "before.mind",
            Path("results/general/match.py"), Path("work/general/official-zero"), Path("work/cup/check/work/iii/external"), Path("work/cup/check/work/iii/external.bin")]


def freeze(player, before, binary):
    import shutil
    assert not (HERE / "frozen.json").exists(), "frozen already"
    shutil.copyfile(player, HERE / "player.mind"); shutil.copyfile(before, HERE / "before.mind"); shutil.copy(binary, "work/general/official-zero")
    (HERE / "frozen.json").write_text(json.dumps({str(f): sha(f) for f in files()}, indent=1) + "\n")


def part(job):
    import match_dev
    a, b, rows, path = job
    if not path.exists():
        path.with_suffix(".tmp").write_text(json.dumps(match_dev.work((f"deep-official-{a}", b, 0, rows, SEED))))
        path.with_suffix(".tmp").replace(path)


def play(shards):
    frozen = json.loads((HERE / "frozen.json").read_text())
    assert frozen == {str(f): sha(f) for f in files()}, "something has changed since the freeze"
    assert not subprocess.check_output(["git", "status", "--porcelain", str(HERE)], text=True), "commit the freeze first"
    LAB.mkdir(parents=True, exist_ok=True)
    for a in ("player", "before"):
        f = Path(f"work/arena/deep-official-{a}")
        f.write_text(f"#!/bin/sh\nexec work/general/official-zero play connect-four {HERE}/{a}.mind\n"); f.chmod(0o755)
    roots = list(enumerate((HERE / "openings.txt").read_text().split()))
    jobs = [(a, b, roots[j::PARTS], LAB / f"{a}.{b}.{j}.json") for a, b in EVENTS for j in range(PARTS)]
    with mp.get_context("spawn").Pool(shards) as pool:
        pool.map(part, jobs, 1)


def report():
    roots, table, lines, signs = (HERE / "openings.txt").read_text().split(), [], [], []
    with gzip.GzipFile(HERE / "games.csv.gz", "wb", mtime=0) as raw:
        raw.write(b"player,opponent,opening,zero_seat,moves,zero_result\n")
        for a, b in EVENTS:
            rows = sorted(x for j in range(PARTS) for x in json.loads((LAB / f"{a}.{b}.{j}.json").read_text()))
            assert [r[:2] for r in rows] == [[i, r] for i, r in enumerate(roots)]
            for _, root, pair in rows:
                for seat, (line, score, _) in enumerate(pair):
                    assert line.startswith(root)
                    raw.write(f"{a},{b},{root},{seat},{line},{score}\n".encode())
                    lines.append("c " + line); signs.append(score * (-1) ** seat)
            pts = [50 + 25 * (p[0][1] + p[1][1]) for *_, p in rows]
            d, flat = 1.96 * stdev(pts) / len(pts) ** .5, [g[1] for *_, p in rows for g in p]
            table.append(dict(player=a, opponent=b, games=len(flat), wins=flat.count(1), draws=flat.count(0), losses=flat.count(-1),
                              score=f"{mean(pts):.2f}", low=f"{mean(pts) - d:.2f}", high=f"{mean(pts) + d:.2f}"))
    said = subprocess.check_output(["work/cup/audit"], text=True, input="\n".join(lines) + "\n").split()
    assert list(map(int, said)) == signs, "the independent referee disagrees"
    with open(HERE / "results.csv", "w") as f:
        w = csv.DictWriter(f, list(table[0]), lineterminator="\n"); w.writeheader(); w.writerows(table)
    met = set((HERE / "met.txt").read_text().split())
    rows = [x for j in range(PARTS) for x in json.loads((LAB / f"player.arena.{j}.json").read_text()) if x[1] not in met]
    pts = [50 + 25 * (p[0][1] + p[1][1]) for *_, p in rows]
    d = 1.96 * stdev(pts) / len(pts) ** .5
    (HERE / "without-met.txt").write_text(f"{2 * len(pts)} games: {mean(pts):.2f}% [{mean(pts) - d:.2f}, {mean(pts) + d:.2f}]\n")
    print((HERE / "without-met.txt").read_text())
    print((HERE / "results.csv").read_text(), len(lines), "games agreed with the independent referee")


sys.modules.setdefault("match_dev", None)
if sys.modules["match_dev"] is None:  # the development runner beside this folder has the same name
    import importlib.util
    spec = importlib.util.spec_from_file_location("match_dev", "results/general/match.py")
    sys.modules["match_dev"] = m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
if __name__ == "__main__":
    job, *rest = sys.argv[1:]
    {"draw": draw, "freeze": freeze, "play": lambda n: play(int(n)), "report": report}[job](*rest)
