"""Supplementary eight-ply qualification. Always score both player orders."""

from collections import defaultdict
from pathlib import Path
from random import Random
import io
import json
import runpy
import sys
import numpy as np

from privileged_data import key, save, digest
from represent2_coverage import base, out
from represent2_self import lab
from represent2_scores import table
from represent_models import check

anchors = [
    "frozen-direct",
    "self-307051",
    "self-307052",
    "primary",
    "runner",
    "net-reflection",
]
path = out / "coverage-starts.txt"


def starts():
    # Only identity filters. The supplementary panel is never used to construct a target.
    old = runpy.run_path("scripts/crossover-reserve.py")
    used = old["used"].copy()
    used.update(map(key, (out / "openings.txt").read_text().splitlines()))
    for p in Path("work/zero-iii").glob("path-30100?.txt"):
        used.update(
            key(r.split()[1])
            for r in p.read_text().splitlines()
            if len(r.split()[1]) == 8
        )
    for p in [*lab.glob("*.visits"), *base.glob("*.visits")]:
        used.update(
            key(r.split()[1])
            for r in p.read_text().splitlines()
            if len(r.split()[1]) == 8
        )
    used.update(
        key(r.split()[2])
        for r in (lab.parent / "fresh.txt").read_text().splitlines()
        if len(r.split()[2]) == 8
    )
    for p in [lab.parent / "examples.txt", base / "full.txt"]:
        used.update(
            key(r.split()[1])
            for r in p.read_text().splitlines()
            if len(r.split()[1]) == 8
        )
    rng = Random(307093)
    roots = []
    for _ in range(500000):
        s = "".join(str(rng.randrange(7)) for _ in range(8))
        x, y = key(s[:6]), key(s)
        if x not in used and y not in used and old["valid"](s):
            roots.append(s)
            used.update([x, y])
            if len(roots) == 512:
                break
    assert len(roots) == 512
    save(path, "\n".join(roots) + "\n")


def entrants():
    check(out / "horizon.sha256")
    specs = json.loads((out / "coverage.json").read_text())
    extra = json.loads((out / "horizon.json").read_text())
    frozen = json.loads((out / "roster.json").read_text())["spec"]
    seen = {}
    aliases = {}
    for name, args in [
        *((k, frozen[k]) for k in anchors if k.startswith("self-")),
        *extra.items(),
    ]:
        identity = (digest(Path(args[0])), args[1], digest(Path(args[2])))
        who = seen.setdefault(identity, name)
        if name in extra:
            aliases[name] = who
            if name == who:
                specs[name] = args
    save(out / "horizon-alias.json", json.dumps(aliases, indent=2) + "\n")
    return specs, aliases


def execute():
    from represent2_exam import config, agent, challenge, FixedArena

    cfg = config()
    check(out / "coverage.sha256")
    specs, _ = entrants()
    cfg["spec"].update(specs)
    opening = path.read_text().splitlines()
    arena = FixedArena()
    raw = []
    for name in anchors + list(specs):
        dest = lab.parent / ("eight-" + name + ".txt")
        if not dest.exists():
            b = agent(cfg, name)
            text = io.StringIO()
            challenge(arena, b, opening, text)
            b.close()
            save(dest, text.getvalue())
        raw.append(dest.read_text())
    arena.close()
    save(out / "eight.txt", "".join(raw))


def verify():
    ref = runpy.run_path("scripts/cup-audit.py")
    opening = path.read_text().splitlines()
    assert (
        len(opening)
        == len({key(s[:6]) for s in opening})
        == len(set(map(key, opening)))
        == 512
    )
    check(out / "coverage.sha256")
    opp = {}
    scores = {}
    wdl = {}
    clean = {}
    labels = {
        key(r.split()[1])
        for k in ("full.txt",)
        for r in (base / k).read_text().splitlines()
    }
    assert not labels.intersection(map(key, opening))
    for r in (out / "eight.txt").read_text().splitlines():
        p, n, name, m, w, d, losses, pts, *games = r.split()
        assert (p, n, m) == ("ARENA", "0", "0") and len(pts) == len(games) == 1024
        assert [pts.count(c) for c in "210"] == list(map(int, (w, d, losses)))
        assert name not in scores
        player = {}
        ok = []
        for i, s in enumerate(games):
            assert s[:8] == opening[i // 2]
            win = ref["winner"](s)
            assert int(pts[i]) == (1 if win is None else 2 * int(win == i % 2))
            for t in range(8, len(s)):
                moves = opp if t % 2 == i % 2 else player
                assert moves.setdefault(s[:t], s[t]) == s[t]
            ok.append(not any(key(s[:j]) in labels for j in range(8, len(s))))
        wdl[name] = [losses, d, w]
        scores[name] = np.array(ref["score"]([2 - int(c) for c in pts]))
        clean[name] = np.array(ok).reshape(-1, 2).all(1)
    specs, aliases = entrants()
    assert list(scores) == anchors + list(specs)
    by_arm = defaultdict(list)
    for k, v in scores.items():
        if k.rsplit("-", 1)[0].endswith(("raw", "spread")):
            by_arm[k.rsplit("-", 1)[0]].append(v)
    for k, v in by_arm.items():
        scores[k] = np.mean(v, axis=0)
        clean[k] = np.logical_and.reduce(
            [clean[n] for n in clean if n.startswith(k + "-")]
        )
    refview = scores["guided-spread"]

    def ci(s):
        return ref["interval"](s.tolist())

    diffs = []
    extra = []
    for k, who in aliases.items():
        control = "self-" + k[1:].split("-")[0]
        d = scores[who] - scores[control]
        diffs.append(d)
        extra.append([k, who, control, *ci(scores[who]), *ci(d)])
    extra.append(
        [
            "mean",
            "all",
            "self",
            *ci(np.mean([scores[u] for u in aliases.values()], axis=0)),
            *ci(np.mean(diffs, axis=0)),
        ]
    )
    table("eight-horizon", "fit alias control pct lower upper delta lo hi", extra)
    rows = []
    for name, x in scores.items():
        use = clean[name] & clean["guided-spread"]
        rows.append(
            [
                name,
                *wdl.get(name, ["", "", ""]),
                *ci(x),
                *ci(x - refview),
                use.sum(),
                *ci((x - refview)[use]),
            ]
        )
        print(rows[-1], flush=True)
    table(
        "eight",
        "name wins draws losses pct low high vs_guided lo hi clean_n clean_delta clean_lo clean_hi",
        rows,
    )
    table(
        "eight-pairs",
        "opening " + " ".join(scores),
        [[s, *[v[j] for v in scores.values()]] for j, s in enumerate(opening)],
    )


if __name__ == "__main__":
    for mode in sys.argv[1:]:
        {"starts": starts, "execute": execute, "verify": verify}[mode]()
