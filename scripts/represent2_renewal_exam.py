"""Final distribution check. The committed 512 starts have two distinct lengths."""

import io
import json
import csv
import runpy
from pathlib import Path
import subprocess
import sys

import numpy as np

from represent2_filter import play, cmd
from represent2_renewal import folder, out, starts, counts
from represent2_scores import table
from represent2_report import ci
from represent2_exam import config, agent, FixedArena, Policy, challenge, populations
from represent_models import check
from privileged_data import key, save, digest

anchors = ("primary", "rule", "net-reflection")


def read():
    cfg = config()
    for tag in ("renewal", "filter", "coverage", "horizon"):
        check(out / (tag + ".sha256"))
    return cfg, json.loads((out / "renewal.json").read_text())


def emergence():
    _, spec = read()
    fingerprint = digest(
        Path(json.loads((out / "horizon.json").read_text())["h307051-2"][2])
    )
    entries = list(csv.DictReader((out / "renewal.csv").open()))
    target = spec["pooled-filter"][1]
    assert len(entries) == 6 * len(counts)
    rows = []
    for n in counts:
        part = [z for z in entries if int(z["games"]) == n]
        assert len(part) == 6
        g = sum(r["shapes"] == target for r in part)
        identical = sum(
            r["shapes"] == target and r["hash"] == fingerprint for r in part
        )
        sizes = [int(r["predicates"]) for r in part]
        rows.append([n, len(part), g, identical, min(sizes), max(sizes)])
    table(
        "emergence",
        "games streams first_full_geometry identical_to_guided min_rules max_rules",
        rows,
    )


def matches():
    cfg, spec = read()
    cases = starts.read_text().splitlines()
    assert (
        len(cases)
        == len(set(map(key, cases)))
        == len({key(s[:6]) for s in cases})
        == 512
    )
    assert [len(s) for s in cases] == [8] * 256 + [10] * 256
    opponent = FixedArena()
    saved = []
    for name in [*spec, *anchors]:
        path = folder.parent / f"renewal-{name}.match"
        if not path.is_file():
            if name in spec:
                b = Policy.__new__(Policy)
                b.name = name
                b.n = b.micros = 0
                b.proc = subprocess.Popen(
                    [cmd, "play", *spec[name]],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                )
            else:
                b = agent(cfg, name)
            f = io.StringIO()
            # Both lengths are even. Each pair has the same first player order.
            challenge(opponent, b, cases, f)
            b.close()
            save(path, f.getvalue())
        saved.append(path.read_text())
    opponent.close()
    save(out / "renewal-games.txt", "".join(saved))


def results():
    cfg, spec = read()
    lines = starts.read_text().splitlines()
    ref = runpy.run_path("scripts/cup-audit.py")
    rows = []
    opponent = {}
    points = {}
    for line in (out / "renewal-games.txt").read_text().splitlines():
        a, g, name, m, w, d, loss, pts, *transcripts = line.split()
        assert (a, g, m) == ("ARENA", "0", "0") and len(pts) == len(transcripts) == 1024
        assert [pts.count(i) for i in "210"] == list(map(int, (w, d, loss)))
        answered = {}
        for i, s in enumerate(transcripts):
            root = lines[i // 2]
            assert s.startswith(root)
            win = ref["winner"](s)
            assert int(pts[i]) == (1 if win is None else 2 * int(win == i % 2))
            for j in range(len(root), len(s)):
                who = opponent if i % 2 == j % 2 else answered
                assert who.setdefault(s[:j], s[j]) == s[j]
        if name in spec:
            assert play("play", spec[name], list(answered)) == list(answered.values())
        x = np.array(ref["score"]([2 - int(q) for q in pts]))
        points[name] = x
        baseline = (
            points[name.replace("-filter", "-plain")]
            if name.endswith("-filter")
            else points["direct-plain"]
        )
        for label, part in [
            ("all", slice(None)),
            ("8", slice(0, 256)),
            ("10", slice(256, None)),
        ]:
            lo = 0 if label != "10" else 512
            hi = 512 if label == "8" else 1024
            score = pts[lo:hi]
            rows.append(
                [
                    name,
                    label,
                    *[score.count(c) for c in "012"],
                    *ci(x[part]),
                    *ci((x - baseline)[part]),
                    *(
                        ci((x - points["pooled-filter"])[part])
                        if "pooled-filter" in points
                        else ["", "", ""]
                    ),
                ]
            )
    assert list(points) == [*spec, *anchors]
    table(
        "renewal-games",
        "name plies won drawn lost pct low high comparison lo hi vs_pooled pooled_low pooled_high",
        rows,
    )
    table(
        "renewal-pairs",
        "opening " + " ".join(points),
        [[s, *[v[j] for v in points.values()]] for j, s in enumerate(lines)],
    )
    for r in rows:
        if r[1] == "all":
            print(r, flush=True)


def panels():
    _, spec = read()
    data = populations()
    sets = [*data["public"], *data["fresh"]]
    states = [s for s, v in sets]
    y = np.array([["XLDW".index(c) for c in v] for s, v in sets])
    best = y.max(1)
    con = ((y > 0) & (y < best[:, None])).any(1)
    n = len(data["public"])
    mark = np.arange(len(states)) < n
    roots = [
        s.split()[1]
        for s in (folder.parent / "verify-primary.txt").read_text().splitlines()
    ]
    originals = {
        r.split()[0]: r.split()[1]
        for r in (out / "filter-moves.txt").read_text().splitlines()
    }
    recorded = []
    reports = []
    archive = []
    for name, s in spec.items():
        acts = "".join(play("play", s, states))
        recorded.append(name + " " + acts + "\n")
        if name.startswith(("direct-", "pooled-")):
            identity = name.split("-")[0].replace("pooled", "pool")
            a = identity + ("_plain" if name.endswith("-plain") else "_filter2")
            print(
                name,
                "agreements",
                sum(i == j for i, j in zip(acts, originals[a], strict=True)),
                flush=True,
            )
        choice = np.array(list(map(int, acts)))
        picked = y[np.arange(len(states)), choice]
        assert min(picked) > 0
        correct = picked == best
        wins = set()
        for pos, line in zip(roots, play("verify", s, roots), strict=True):
            b, z, c, w = line.split()
            assert b == pos and z in ("W", "F")
            if z == "W":
                wins.add(b)
            archive.append(f"{name} {line}\n")
        if name.endswith("-plain"):
            old = correct
            prev = wins
        row = [name]
        for region in [con & mark, con & ~mark]:
            row.extend(
                [
                    region.sum(),
                    correct[region].sum(),
                    100 * correct[region].mean(),
                    (region & correct & ~old).sum(),
                    (region & old & ~correct).sum(),
                ]
            )
        row.extend([len(wins), len(wins - prev), len(prev - wins)])
        print(row, flush=True)
        reports.append(row)
    table(
        "renewal-exams",
        "name public public_optimal public_pct gains_public losses_public fresh fresh_optimal fresh_pct gains_fresh losses_fresh guaranteed gains losses",
        reports,
    )
    save(out / "renewal-moves.txt", "".join(recorded))
    save(out / "renewal-proofs.txt", "".join(archive))


if __name__ == "__main__":
    for action in sys.argv[1:]:
        {
            "emergence": emergence,
            "matches": matches,
            "results": results,
            "panels": panels,
        }[action]()
