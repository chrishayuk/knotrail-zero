"""Retrospectively cross score features and the same learned program."""

import io
import json
import subprocess

import numpy as np
from privileged_data import save
from represent2_depth import lab, root
from represent2_exam import (
    config,
    Policy,
    FixedArena,
    challenge,
    populations,
    proof_cases,
)
from represent2_filter import play, cmd
from represent2_scores import table
from represent2_report import ci, grouped, source, ref

folder = lab / "factorial"


def factorial(x):
    raw, with_rule, linked, both = x
    return {
        "raw": raw,
        "raw_rules": with_rule,
        "linked": linked,
        "linked_rules": both,
        "score_gain_plain": linked - raw,
        "score_gain_rules": both - with_rule,
        "rule_gain_raw": with_rule - raw,
        "rule_gain_linked": both - linked,
        "interaction": (both - linked) - (with_rule - raw),
    }


def match(player, arena, spec, starts, archive):
    f = folder / f"{player}.game"
    if player in archive:
        text = archive[player]
    else:
        if not f.exists():
            b = Policy.__new__(Policy)
            b.name = player
            b.n = b.micros = 0
            b.proc = subprocess.Popen(
                [cmd, "play", *spec],
                text=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            out = io.StringIO()
            challenge(arena, b, starts, out)
            b.close()
            save(f, out.getvalue())
        text = f.read_text().strip()
    a, n, k, m, w, d, lost, pts, *games = text.split()
    assert (a, n, k, m) == ("ARENA", "0", player, "0")
    assert len(games) == len(pts) == 1024
    assert [pts.count(c) for c in "210"] == list(map(int, (w, d, lost)))
    scores = []
    turns = {}
    for i, s in enumerate(games):
        scores.append(ref["check_game"](i, s, int(pts[i]), starts))
        for j in range(6, len(s)):
            if i % 2 != j % 2:
                assert turns.setdefault(s[:j], s[j]) == s[j]
    assert play("play", spec, list(turns)) == list(turns.values())
    return np.array(ref["score"](scores)), text


def main():
    cfg = config()["spec"]
    folder.mkdir(exist_ok=True)
    data = populations()
    cases = proof_cases()
    boards = data["public"] + data["fresh"]
    labels = np.array([["XLDW".index(i) for i in v] for _, v in boards])
    best = labels.max(1)
    mask = ((labels > 0) & (labels < best[:, None])).any(1)
    states = [s for s, _ in boards]
    start = len(data["held"])
    known = {
        n: q[start : start + len(states)]
        for n, q in map(str.split, (root / "decisions.txt").read_text().splitlines())
    }
    roots = {}
    for k, s, w, *_ in map(str.split, (root / "proofs.txt").read_text().splitlines()):
        roots.setdefault(k, {})[s] = w
    archive = {
        r.split()[2]: r for r in (root / "games-arena.txt").read_text().splitlines()
    }
    lines = (root / "openings.txt").read_text().splitlines()
    geometry = json.loads((root / "design.json").read_text())["command"][4]
    moves, proofs, games, records = [], [], [], []
    arenas, decisions, strategies = [], [], []
    arena = FixedArena()
    for i in range(3):
        raw = f"matched-{i}"
        linked = f"repeat-{i}" if i else "primary"
        assert cfg[linked][2] == cfg["primary"][2]
        for name, src, mode in [
            (raw, raw, "plain"),
            (raw + "-rules", raw, "return"),
            (f"bare-{i}" if i else "ungated", linked, "plain"),
            (linked, linked, "return"),
        ]:
            spec = [cfg[src][0], geometry, cfg["primary"][2], mode]
            file = folder / (name + ".moves")
            if not file.exists():
                save(file, "".join(play("play", spec, states)))
            text = file.read_text()
            if name in known:
                assert text == known[name]
            moves.append(name + " " + text + "\n")
            got = labels[np.arange(len(states)), list(map(int, text))]
            assert (got > 0).all()
            ok = (got == best).astype(float)
            decisions.append(ok)
            file = folder / (name + ".proof")
            if not file.exists():
                save(file, "\n".join(play("verify", spec, cases)) + "\n")
            won = []
            for s, r in zip(cases, file.read_text().splitlines(), strict=True):
                t, w, _, path = r.split()
                assert s == t and w in ("F", "W")
                if name in roots:
                    assert roots[name][s] == w
                if w == "F":
                    line = s + path.translate(str.maketrans("1234567", "0123456"))
                    assert ref["winner"](line) != len(s) % 2
                won.append(float(w == "W"))
                proofs.append(name + " " + r + "\n")
            strategies.append(np.array(won))
            scores, trace = match(name, arena, spec, lines, archive)
            if name not in archive:
                games.append(trace + "\n")
            arenas.append(scores)
            n = len(data["public"])
            records.append(
                [
                    i,
                    name,
                    mode,
                    *ci(scores),
                    int((ok * mask)[:n].sum()),
                    int((ok * mask)[n:].sum()),
                    int(sum(won)),
                ]
            )
            print(records[-1], flush=True)
    arena.close()
    save(root / "factorial-moves.txt", "".join(moves))
    save(root / "factorial-proofs.txt", "".join(proofs))
    save(root / "factorial-games.txt", "".join(games))
    table("factorial", "index name mode arena lo hi public fresh guaranteed", records)

    def means(x):
        return factorial(np.asarray(x).reshape(3, 4, -1).mean(0))

    a, d, p = map(means, (arenas, decisions, strategies))
    ids = np.array([int(i) for i, _, _ in source()])
    assert len(ids) == len(mask) - n
    rows = []
    for k in a:
        rows.append(
            [
                k,
                *ci(a[k]),
                100 * d[k][:n][mask[:n]].mean(),
                *grouped(d[k][n:], mask[n:], ids),
                p[k].sum(),
            ]
        )
    table(
        "factorial-mean",
        "contrast arena lo hi public fresh fresh_low fresh_high guarantees",
        rows,
    )
    transitions = []
    for i in range(3):
        for x, y in ((0, 1), (2, 3), (0, 2), (1, 3)):
            before, after = i * 4 + x, i * 4 + y
            row = [i, records[before][1], records[after][1]]
            delta = (decisions[after] - decisions[before]) * mask
            for change in (
                delta[:n],
                delta[n:],
                strategies[after] - strategies[before],
            ):
                row.extend([(change > 0).sum(), (change < 0).sum()])
                if y == x + 1:
                    assert not (change < 0).any()
            transitions.append(row)
    table(
        "factorial-changes",
        "index old new public_g public_l fresh_g fresh_l proof_g proof_l",
        transitions,
    )


if __name__ == "__main__":
    main()
