"""Re-query old neural-opponent actions and sample fresh fixed-budget replays."""

from pathlib import Path
import json, gzip
import o, c
from events import roles, ask, schedule, raw, seed


def pilot():
    observed = hits = 0
    folder = Path("search-study/twin/results")
    roots = (folder / "ot-starts.txt").read_text().splitlines()
    with gzip.open(folder / "ot-external.gz", "rt") as f:
        for row in f:
            arm, op, i, seat, score, line, *_ = row.split()
            if op != "net":
                continue
            root = roots[int(i)]
            assert line.startswith(root)
            board = o.start()
            path = []
            for j, m in enumerate(bytes.fromhex(line)):
                turn = "BW"[j % 2]
                if m != 64 and j >= len(root) // 2 and j % 2 != int(seat):
                    legal = o.options(board, turn)
                    pred = o.external(board, path, legal, "azg")[0]
                    observed += 1
                    hits += int(pred == m)
                o.apply(board, turn, m)
                path.append(m)
    assert observed > 0
    return {"network_moves": observed, "same_as_pilot": hits}


def sample():
    counts = {}
    for g in "co":
        meta = json.loads((raw / (g + ".json")).read_text())
        for a, b, n, us, size in schedule(g):
            if us:
                continue
            name = f"{g}-{a}-{b}-{n}-{us}"
            count = 0
            for i in (0, size - 1):
                pair = json.loads((raw / name / str(i)).read_text())
                root = meta["roots"][i]
                for seat, (line, score, log) in enumerate(pair):
                    moves = (
                        list(map(int, line)) if g == "c" else list(bytes.fromhex(line))
                    )
                    k = len(root) if g == "c" else len(root) // 2
                    if g == "o":
                        board = o.replay(moves[:k])
                    for ply in range(k, len(moves)):
                        m = moves[ply]
                        role = (a, b)[(ply + seat) % 2]
                        if role in roles:
                            if g == "c":
                                r = ask(
                                    [
                                        "championship2/target/release/zero-iii",
                                        role,
                                        "100",
                                    ],
                                    line[:ply],
                                )
                            else:
                                x, y = "BW"[ply % 2], "WB"[ply % 2]
                                q = f"{o.bits(board,x)} {o.bits(board,y)} {role} {seed(g,i,ply)} {ply} 100"
                                r = ask(["work/othello/zero-othello"], q)
                            assert int(r.split()[0]) == m, (name, i, seat, ply)
                            count += 1
                        if g == "o":
                            o.apply(board, "BW"[ply % 2], m)
            assert count > 0
            counts[name] = count
    return counts


if __name__ == "__main__":
    p = pilot()
    print(p, flush=True)
    p["fixed_decisions"] = sample()
    print("Frozen moves matched", sum(p["fixed_decisions"].values()))
    Path("work/cup/recheck.json").write_text(json.dumps(p, indent=2) + "\n")
