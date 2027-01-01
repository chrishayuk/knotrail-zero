"""The match of PROTOCOL.md. draw | freeze BINARY | play SHARDS | report"""
import csv, gzip, importlib.util, json, runpy, shutil, subprocess, sys, multiprocessing as mp
from pathlib import Path
from statistics import mean, stdev
sys.path[:0] = ["foundation/cup", "neural"]
HERE, LAB, OLD = Path("results/general/again"), Path("work/general/again"), Path("results/general/official")
PAIRS, PARTS, SEED, BIN = 2048, 64, 20270103, "work/general/again-zero"
EVENTS = [("again", "arena"), ("again", "arena-checked"), ("again", "official")]
ROLES = {"again": "deep-again", "official": "deep-again-official", "arena": "arena", "arena-checked": "arena-checked"}


def load(path):
    spec = importlib.util.spec_from_file_location("m", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


sha = load(OLD / "match.py").sha


def draw():
    m = load(OLD / "match.py")
    m.HERE, m.PAIRS, m.SEED = LAB, 2600, SEED
    LAB.mkdir(parents=True, exist_ok=True)
    m.draw()
    key = runpy.run_path("scripts/crossover-reserve.py")["key"]
    met = {key(r["moves"][:8]) for f in (OLD, OLD.parent / "field") for r in csv.DictReader(gzip.open(f / "games.csv.gz", "rt"))}
    out = [s for s in (LAB / "openings.txt").read_text().split() if key(s) not in met][:PAIRS]
    assert len(out) == PAIRS and not (HERE / "openings.txt").exists()
    (HERE / "openings.txt").write_text("\n".join(out) + "\n")


def files():
    return [HERE / n for n in ("match.py", "PROTOCOL.md", "openings.txt", "player.mind", "player.knot")] + [
        OLD / "player.mind", OLD.parent / "match.py", Path(BIN), Path("work/cup/check/work/iii/external"), Path("work/cup/check/work/iii/external.bin")]


def freeze(binary):
    assert not (HERE / "frozen.json").exists(), "frozen already"
    shutil.copy(binary, BIN)
    (HERE / "frozen.json").write_text(json.dumps({str(f): sha(f) for f in files()}, indent=1) + "\n")


def part(job):
    a, b, rows, path = job
    if not path.exists():
        done = load(OLD.parent / "match.py").work((ROLES[a], ROLES[b], 0, rows, SEED))
        path.with_suffix(".tmp").write_text(json.dumps(done)); path.with_suffix(".tmp").replace(path)


def play(shards):
    assert json.loads((HERE / "frozen.json").read_text()) == {str(f): sha(f) for f in files()}, "something has changed since the freeze"
    assert not subprocess.check_output(["git", "status", "--porcelain", str(HERE)], text=True), "commit the freeze first"
    for role, folder in ("again", HERE), ("official", OLD):
        f = Path("work/arena") / ROLES[role]
        f.write_text(f"#!/bin/sh\nexec {BIN} play connect-four {folder}/player.mind\n"); f.chmod(0o755)
    roots = list(enumerate((HERE / "openings.txt").read_text().split()))
    jobs = [(a, b, roots[j::PARTS], LAB / f"{a}.{b}.{j}.json") for a, b in EVENTS for j in range(PARTS)]
    with mp.get_context("spawn").Pool(shards) as pool:
        pool.map(part, jobs, 1)


def report():
    roots, table, lines, signs = (HERE / "openings.txt").read_text().split(), [], [], []
    with gzip.GzipFile(HERE / "games.csv.gz", "wb", mtime=0) as raw:
        raw.write(b"player,opponent,opening,player_seat,moves,player_result\n")
        for a, b in EVENTS:
            rows = sorted(x for j in range(PARTS) for x in json.loads((LAB / f"{a}.{b}.{j}.json").read_text()))
            assert [r[:2] for r in rows] == [[i, r] for i, r in enumerate(roots)]
            for _, root, pair in rows:
                for seat, (line, score, _) in enumerate(pair):
                    assert line.startswith(root)
                    raw.write(f"{a},{b},{root},{seat},{line},{score}\n".encode())
                    lines.append("c " + line); signs.append(score * (-1) ** seat)
            pts, flat = [50 + 25 * (p[0][1] + p[1][1]) for *_, p in rows], [g[1] for *_, p in rows for g in p]
            d = 1.96 * stdev(pts) / len(pts) ** .5
            table.append([a, b, len(flat), flat.count(1), flat.count(0), flat.count(-1), f"{mean(pts):.2f}", f"{mean(pts) - d:.2f}", f"{mean(pts) + d:.2f}"])
    said = subprocess.check_output(["work/cup/audit"], text=True, input="\n".join(lines) + "\n").split()
    assert list(map(int, said)) == signs, "the independent referee disagrees"
    with open(HERE / "results.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("player opponent games wins draws losses score low high".split()); w.writerows(table)
    print((HERE / "results.csv").read_text(), len(lines), "games agreed with the independent referee")


if __name__ == "__main__":
    job, *rest = sys.argv[1:]
    {"draw": draw, "freeze": freeze, "play": lambda n: play(int(n)), "report": report}[job](*rest)
