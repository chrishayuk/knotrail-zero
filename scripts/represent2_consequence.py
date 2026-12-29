"""Independent game value accounting, entirely downstream of all fits."""

import numpy as np
import runpy
from collections import defaultdict
from privileged_data import solve, save, digest
from represent2_exam import config, agent
from represent2_depth import root, lab
from represent2_scores import table
from represent2_dev import status
from represent2_replication import templates
from represent2_audit import select
from represent2_report import grouped, ci


def label(lines):
    folder = lab / "audit"
    folder.mkdir(exist_ok=True)
    data = {}
    paths = []
    for j in range(0, len(lines), 256):
        p = folder / f"{j}.txt"
        chunk = lines[j : j + 256]
        if not p.is_file():
            save(p, solve(chunk))
        rows = [line.split() for line in p.read_text().splitlines()]
        assert [s for s, v in rows] == chunk
        data.update(rows)
        paths.append(p)
        if j % 4096 == 0:
            print("adjudicated", j, len(lines), flush=True)
    save(root / "adjudication.sha256", "".join(f"{digest(p)}  {p}\n" for p in paths))
    return data


def phase(ply):
    return (
        "early" if ply < 12 else "middle" if ply < 20 else "late" if ply < 26 else "end"
    )


def audit():
    cfg = config()
    ref = runpy.run_path("scripts/cup-audit.py")
    primary = [
        a.split()
        for a in (root / "games-arena.txt").read_text().splitlines()
        if a.split()[2] == "primary"
    ]
    assert len(primary) == 1
    p, n, _, m, w, d, loss, points, *games = primary[0]
    assert len(games) == 1024 and (p, n, m) == ("ARENA", "0", "0")
    starts = (root / "openings.txt").read_text().splitlines()
    paths = list(dict.fromkeys(s[:j] for s in games for j in range(6, len(s))))
    results = label(paths)
    names = [
        "primary",
        "ARENA",
        "rule",
        "runner",
        "net-reflection",
        "self-307051",
        "self-307052",
    ]
    choices = defaultdict(dict)
    raw = []
    for name in names:
        policy = agent(cfg, name)
        actions = policy.choices(paths, range(len(paths)))
        policy.close()
        choices[name].update(zip(paths, actions, strict=True))
        raw.append(name + " " + "".join(map(str, actions)) + "\n")
        print(name, len(actions), flush=True)
    save(root / "match-actions.txt", "".join(raw))
    masks = templates(select("full", 2938))
    categories = {s: status(s, masks) for s in paths}
    logs = []
    ledger = []
    turn = []
    startscores = []
    for game, (s, z) in enumerate(zip(games, points, strict=True)):
        earned = ref["check_game"](game, s, int(z), starts)
        begin = None
        prev = None
        returned = given = 0
        for t in range(6, len(s)):
            prefix = s[:t]
            c = int(s[t])
            student = int((game + t) % 2 == 1)
            value = [("XLDW".index(x) - 1) for x in results[prefix]]
            best = max(value)
            con = any(0 <= k < best for k in value)
            if prev is not None:
                assert best == 2 - prev
            else:
                begin = best if student else 2 - best
            prev = value[c]
            assert prev >= 0
            paid = best - prev
            if student:
                given += paid
            else:
                returned += paid
            moves = [choices[k][prefix] for k in names]
            assert moves[1 - student] == c
            assert all(value[m] >= 0 for m in moves)
            row = [
                game,
                t,
                phase(t),
                categories[prefix],
                student,
                int(con),
                best,
                prev,
                paid,
                *[best - value[m] for m in moves],
            ]
            logs.append(row)
            turn.append([game // 2, student, t, con, paid, *row[9:]])
        assert (prev if student else 2 - prev) == earned
        assert begin + returned - given == earned
        ledger.append([game, s[:6], begin / 2, given / 2, returned / 2, earned / 2])
        startscores.append(begin)
    assert all(a + b == 2 for a, b in zip(startscores[::2], startscores[1::2]))
    table("balance", "game start perfect paid received actual", ledger)
    table(
        "turns",
        "game ply phase predicate student consequential best chosen paid "
        + " ".join(names),
        logs,
    )
    data = np.asarray(turn, dtype=int)
    groups, seat, t, con, cost = data[:, :5].T
    con = con.astype(bool)
    tags = np.array([r[3] for r in logs])
    masks = {
        "all": np.ones_like(con),
        "early": t < 12,
        "middle": (12 <= t) & (t < 20),
        "late": (20 <= t) & (t < 26),
        "end": t >= 26,
        "own": tags == "own",
        "opposite": tags == "opposite",
        "neither": tags == "neither",
    }
    for j in range(6, 42, 2):
        masks[str(j)] = (t >= j) & (t < j + 2)
    rows = []
    comparisons = []
    for k, mask in masks.items():
        student = (seat == 1) & mask
        other = (seat == 0) & mask
        net = np.bincount(
            groups, weights=25 * (1 - 2 * seat) * cost * mask, minlength=512
        )
        rows.append(
            [
                k,
                mask.sum(),
                (student & con).sum(),
                (other & con).sum(),
                cost[student].sum() / 2,
                cost[other].sum() / 2,
                *ci(net),
            ]
        )
        for j, who in enumerate(names):
            delta = data[:, 5 + j]
            for sample, keep in [
                ("both", mask),
                ("student", student),
                ("opponent", other),
            ]:
                use = keep & con
                if not use.any():
                    continue
                agreement = delta == 0
                gap = agreement.astype(int) - (data[:, 6] == 0)
                comparisons.append(
                    [
                        k,
                        sample,
                        who,
                        use.sum(),
                        agreement[use].sum(),
                        *grouped(agreement, use, groups),
                        *grouped(gap, use, groups),
                        delta[use].sum() / 2,
                    ]
                )
    table(
        "consequences",
        "phase decisions student_consequential opponent_consequential paid received net_pp lo hi",
        rows,
    )
    table(
        "match-accuracy",
        "phase turns model n optimal pct lo hi vs_arena delta_lo delta_hi concession_points",
        comparisons,
    )
    print(rows[:8], flush=True)


if __name__ == "__main__":
    audit()
