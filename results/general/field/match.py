"""The championship of PROTOCOL.md. draw | play SHARDS | report"""
import csv, gzip, importlib.util, itertools, json, runpy, subprocess, sys, multiprocessing as mp
from pathlib import Path
from statistics import mean, stdev
sys.path[:0] = ["foundation/cup", "neural"]
HERE, LAB, PAIRS, PARTS, SEED = Path("results/general/field"), Path("work/general/field"), 1024, 48, 20270102
ROLES = {"zero": "deep-official-player", "zero-iii": "direct", "zero-i": "old-direct", "network": "arena"}


def load(path):
    spec = importlib.util.spec_from_file_location("m", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def draw():
    m = load("results/general/official/match.py")
    m.HERE, m.PAIRS, m.SEED = LAB, 1200, SEED
    LAB.mkdir(parents=True, exist_ok=True)
    m.draw()
    key = runpy.run_path("scripts/crossover-reserve.py")["key"]
    met = {key(r["moves"][:8]) for r in csv.DictReader(gzip.open("results/general/official/games.csv.gz", "rt"))}
    out = [s for s in (LAB / "openings.txt").read_text().split() if key(s) not in met][:PAIRS]
    assert len(out) == PAIRS and not (HERE / "openings.txt").exists()
    (HERE / "openings.txt").write_text("\n".join(out) + "\n")


def part(job):
    a, b, rows, path = job
    if not path.exists():
        done = load("results/general/match.py").work((ROLES[a], ROLES[b], 0, rows, SEED))
        path.with_suffix(".tmp").write_text(json.dumps(done)); path.with_suffix(".tmp").replace(path)


def play(shards):
    assert not subprocess.check_output(["git", "status", "--porcelain", str(HERE)], text=True), "commit the protocol first"
    frozen = json.loads(Path("results/general/official/frozen.json").read_text())
    sha = load("results/general/official/match.py").sha
    assert all(sha(f) == h for f, h in frozen.items()), "the player or the network has changed"
    roots = list(enumerate((HERE / "openings.txt").read_text().split()))
    jobs = [(a, b, roots[j::PARTS], LAB / f"{a}.{b}.{j}.json") for a, b in itertools.combinations(ROLES, 2) for j in range(PARTS)]
    with mp.get_context("spawn").Pool(shards) as pool:
        pool.map(part, jobs, 1)


def report():
    table, lines, signs, total = [], [], [], {r: [] for r in ROLES}
    with gzip.GzipFile(HERE / "games.csv.gz", "wb", mtime=0) as raw:
        raw.write(b"player,opponent,opening,player_seat,moves,player_result\n")
        for a, b in itertools.combinations(ROLES, 2):
            rows = sorted(x for j in range(PARTS) for x in json.loads((LAB / f"{a}.{b}.{j}.json").read_text()))
            assert [r[1] for r in rows] == (HERE / "openings.txt").read_text().split()
            for _, root, pair in rows:
                for seat, (line, score, _) in enumerate(pair):
                    assert line.startswith(root)
                    raw.write(f"{a},{b},{root},{seat},{line},{score}\n".encode())
                    lines.append("c " + line); signs.append(score * (-1) ** seat)
            pts, flat = [50 + 25 * (p[0][1] + p[1][1]) for *_, p in rows], [g[1] for *_, p in rows for g in p]
            d = 1.96 * stdev(pts) / len(pts) ** .5
            total[a].append(mean(pts)); total[b].append(100 - mean(pts))
            table.append([a, b, len(flat), flat.count(1), flat.count(0), flat.count(-1), f"{mean(pts):.2f}", f"{mean(pts) - d:.2f}", f"{mean(pts) + d:.2f}"])
    said = subprocess.check_output(["work/cup/audit"], text=True, input="\n".join(lines) + "\n").split()
    assert list(map(int, said)) == signs, "the independent referee disagrees"
    with open(HERE / "results.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("player opponent games wins draws losses score low high".split()); w.writerows(table)
    with open(HERE / "standings.csv", "w") as f:
        f.write("player,mean\n" + "".join(f"{r},{mean(v):.2f}\n" for r, v in sorted(total.items(), key=lambda x: -mean(x[1]))))
    print((HERE / "results.csv").read_text() + (HERE / "standings.csv").read_text(), len(lines), "games agreed with the referee")


if __name__ == "__main__":
    job, *rest = sys.argv[1:]
    {"draw": draw, "play": lambda n: play(int(n)), "report": report}[job](*rest)
