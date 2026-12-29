"""Set-valued Direct control. Recheck the unchanged scores and archived prefixes."""

import io
import json
from pathlib import Path
import runpy
import subprocess
import sys

import numpy as np
from privileged_data import save, digest
from represent_models import check
from represent2_self import ledger, anchors, seeds
from represent2_depth import root, lab
from represent2_mine import exe
from represent2_scores import table
from represent2_eight import path as starts
from represent2_report import ci

study = lab / "filters"
study.mkdir(exist_ok=True)
cmd = "target/release/examples/relations_filter"
variants = ("plain", "return2", "filter1", "filter2", "filter3")


def load(name):
    return json.loads((root / (name + ".json")).read_text())


def freeze():
    for k in ("players", "coverage", "horizon"):
        check(root / (k + ".sha256"))
    players = load("roster")["spec"]
    full = load("coverage")["full-spread-307101"][0]
    rules = load("horizon")
    frozen = {}
    for name, source, seed in [
        ("direct", "direct", seeds[0]),
        ("pool", full, seeds[0]),
    ] + [(f"self-{s}", players[f"self-{s}"][0], s) for s in seeds]:
        assert anchors(seed) == anchors(seeds[0])
        for h in range(1, 5):
            assert len({digest(Path(rules[f"h{s}-{h}"][2])) for s in seeds}) == 1
        assert digest(Path(rules[f"h{seed}-4"][2])) == digest(
            Path(rules[f"h{seed}-3"][2])
        )
        for v in variants:
            depth = 1 if v == "plain" else int(v[-1])
            spec = [
                source,
                anchors(seed),
                rules[f"h{seed}-{depth}"][2],
                v.rstrip("1234"),
            ]
            frozen[f"{name}_{v}"] = spec
    save(root / "filter.json", json.dumps(frozen, indent=2) + "\n")
    ledger(
        "filter",
        [root / (k + ".sha256") for k in ("players", "coverage", "horizon")]
        + [
            root / "filter.md",
            root / "filter.json",
            starts,
            Path("examples/relations_filter.rs"),
            Path("scripts/represent2_filter.py"),
        ],
    )


def read():
    for k in ("filter", "players", "coverage", "horizon"):
        check(root / (k + ".sha256"))
    return load("filter")


def play(mode, spec, lines, bin=cmd):
    return subprocess.check_output(
        [bin, mode, *spec], input="\n".join(lines) + "\n", text=True
    ).splitlines()


def mask_inputs(lines, geometry):
    from represent2_replay import fields, histogram, geometry as edges

    assert len(histogram(4)) > 0
    e = edges(b"".join(int(m, 16).to_bytes(8, "little") for m in geometry.split("/")))
    for i in range(0, len(lines), 128):
        seq = lines[i : i + 128]
        ix, c, view = fields(seq, e)
        yield len(seq), ix, c, view


def filtered(lines, spec, old):
    code = [tuple(map(int, r.split())) for r in Path(spec[2]).read_text().splitlines()]
    changed = []
    allowed = []
    sizes = []
    for n, ix, col, view in mask_inputs(lines, spec[1]):
        permitted = np.zeros((n, 7), bool)
        permitted[ix, col] = True
        free = np.ones(n, bool)
        for field, mask in code:
            m = np.zeros_like(permitted)
            m[ix, col] = (mask >> view[:, field]) & 1
            sel = free & m.any(1)
            permitted[sel] = m[sel]
            free[sel] = False
        allowed.extend(permitted)
        sizes.extend(permitted.sum(1).tolist())
        changed.extend((~free).tolist())
    can = np.array(allowed)
    return can, can[np.arange(len(lines)), old], np.array(changed), np.array(sizes)


def panels():
    from represent2_exam import populations

    data = populations()
    sets = [*data["public"], *data["fresh"]]
    n = len(data["public"])
    labels = np.array([["XLDW".index(c) for c in v] for s, v in sets])
    best = labels.max(1)
    con = ((labels > 0) & (labels < best[:, None])).any(1)
    states = [s for s, v in sets]
    offset = len(data["held"])
    prior = {
        name: np.array(list(map(int, z[offset : offset + len(sets)])))
        for name, z in map(str.split, (root / "decisions.txt").read_text().splitlines())
    }
    proof = {k: set() for k in prior}
    roots = []
    for k, s, z, *_ in map(str.split, (root / "proofs.txt").read_text().splitlines()):
        if k == "primary":
            roots.append(s)
        if z == "W":
            proof[k].add(s)
    scripts = read()
    reports = []
    traces = []
    moves = []
    saved = {}
    for k, spec in scripts.items():
        name, arm = k.split("_")
        case = study / (k + ".moves")
        if not case.is_file():
            save(case, "".join(play("play", spec, states)) + "\n")
        a = np.array(list(map(int, case.read_text().strip())))
        assert len(a) == len(states)
        got = labels[np.arange(len(a)), a]
        assert min(got) > 0
        correct = best == got
        moves.append(k + " " + case.read_text())
        file = study / (k + ".proof")
        if not file.exists():
            save(file, "\n".join(play("verify", spec, roots)) + "\n")
        wins = set()
        for s, line in zip(roots, file.read_text().splitlines(), strict=True):
            pos, flag, _, witness = line.split()
            assert pos == s and flag in ("W", "F")
            if flag == "W":
                wins.add(s)
            traces.append(k + " " + line + "\n")
        if arm == "plain":
            old = a
            ref = correct
            before = wins
            shadow = "frozen-direct" if name == "direct" else name
            if shadow in prior:
                assert np.array_equal(old, prior[shadow]) and wins == proof[shadow]
            else:
                assert np.array_equal(
                    old,
                    np.array(
                        list(map(int, play("play", [spec[0], "share"], states, exe)))
                    ),
                )
        if arm.startswith("filter") or arm == "return2":
            can, eligible, restricted, size = filtered(states, spec, old)
            assert can[np.arange(len(a)), a].all()
            if arm.startswith("filter"):
                assert np.array_equal(a == old, eligible)
            else:
                assert np.array_equal(a[restricted], can.argmax(1)[restricted])
                assert (a[~restricted] == old[~restricted]).all()
            altered = int(((a != old) & eligible).sum())
            multi = int((restricted & (size > 1)).sum())
        else:
            altered = multi = 0
        saved[k] = wins
        fields = [k, (a != old).sum(), altered, multi]
        for region in [np.arange(len(a)) < n, np.arange(len(a)) >= n]:
            include = con & region
            fields.extend(
                [
                    include.sum(),
                    (correct & include).sum(),
                    100 * correct[include].mean(),
                    (correct & ~ref & include).sum(),
                    (~correct & ref & include).sum(),
                ]
            )
        fields.extend([len(before), len(wins), len(wins - before), len(before - wins)])
        reports.append(fields)
        print(fields, flush=True)
    table(
        "filter-panels",
        "model changed changed_when_eligible multi public correct_public pct_public gained_public lost_public fresh correct_fresh pct_fresh gained_fresh lost_fresh prior guaranteed added lost",
        reports,
    )
    table(
        "filter-order",
        "base before after retained added lost",
        [
            [name, j, k, len(b & a), len(a - b), len(b - a)]
            for name in ("direct", "pool", *[f"self-{s}" for s in seeds])
            for j, k in [
                ("plain", "filter1"),
                ("filter1", "filter3"),
                ("filter3", "filter2"),
                ("return2", "filter2"),
            ]
            for b, a in [(saved[name + "_" + j], saved[name + "_" + k])]
        ],
    )
    save(root / "filter-proofs.txt", "".join(traces))
    save(root / "filter-moves.txt", "".join(moves))


def matches():
    from represent2_exam import FixedArena, Policy, challenge, config

    config()
    ref = runpy.run_path("scripts/cup-audit.py")
    specs = read()
    lines = starts.read_text().splitlines()
    assert len(lines) == 512
    archived = {r.split()[2]: r for r in (root / "eight.txt").read_text().splitlines()}
    arena = FixedArena()
    result = []
    aliases = {"direct_plain": "frozen-direct", "pool_plain": "full-spread-307101"}
    for s in seeds:
        aliases[f"self-{s}_plain"] = f"self-{s}"
        aliases[f"self-{s}_return2"] = f"h{s}-2"
    transcripts = []
    unique = {}
    opponents = {}
    for k, spec in specs.items():
        temp = study / (k + ".games")
        if k in aliases:
            raw = archived[aliases[k]].split()
            raw[2] = k
            save(temp, " ".join(raw) + "\n")
        if not temp.exists():
            b = Policy.__new__(Policy)
            b.name = k
            b.n = b.micros = 0
            b.proc = subprocess.Popen(
                [cmd, "play", *spec],
                text=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
            )
            f = io.StringIO()
            challenge(arena, b, lines, f)
            b.close()
            save(temp, f.getvalue())
        text = temp.read_text()
        p, n, name, m, w, d, lost, pt, *games = text.split()
        assert (p, n, name, m) == ("ARENA", "0", k, "0")
        assert len(pt) == len(games) == 1024
        assert [pt.count(c) for c in "210"] == list(map(int, (w, d, lost)))
        student = {}
        for i, line in enumerate(games):
            assert line[:8] == lines[i // 2]
            win = ref["winner"](line)
            assert int(pt[i]) == (1 if win is None else 2 * int(win == i % 2))
            for t in range(8, len(line)):
                choices = opponents if t % 2 == i % 2 else student
                assert choices.setdefault(line[:t], line[t]) == line[t]
        assert list(student.values()) == play("play", spec, list(student))
        unique[k] = np.array(ref["score"]([2 - int(x) for x in pt]))
        base = k.split("_")[0] + "_plain"
        result.append([k, lost, d, w, *ci(unique[k]), *ci(unique[k] - unique[base])])
        transcripts.append(text)
    arena.close()
    table("filter-games", "entry wins draws losses pct lo hi delta d_lo d_hi", result)
    save(root / "filter-games.txt", "".join(transcripts))
    table(
        "filter-shift",
        "variant mean_pct lo hi change lo_change hi_change",
        [
            [
                v,
                *ci(np.mean([unique[f"self-{s}_{v}"] for s in seeds], axis=0)),
                *ci(
                    np.mean(
                        [
                            unique[f"self-{s}_{v}"] - unique[f"self-{s}_plain"]
                            for s in seeds
                        ],
                        axis=0,
                    )
                ),
            ]
            for v in variants
        ],
    )


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        {"freeze": freeze, "panels": panels, "matches": matches}[arg]()
