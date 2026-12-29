"""Where do the gains arise? No assessment data. Condition on learned signals."""

import subprocess
from collections import defaultdict
import numpy as np
from represent2_depth import lab
from represent2_audit import select
from represent2_replication import templates
from represent2_scores import development, table
from represent2_mine import exe


def status(s, rules):
    b = {}
    h = [0] * 7
    for i, x in enumerate(map(int, s)):
        b[x, h[x]] = i % 2
        h[x] += 1
    for side in (0, 1):
        for x, y in enumerate(h):
            if y < 6 and any(
                all(b.get((x + dx, y + dy)) == (len(s) + side) % 2 for dx, dy in path)
                for path in rules
            ):
                return ("own", "opposite")[side]
    return "neither"


def predictions(name, lines):
    fn = "initial" if name.endswith("+") else ""
    path = lab / (name.rstrip("+") + ".diag" + (".initial" if fn else ""))
    return np.array(
        list(
            map(
                int,
                subprocess.check_output(
                    [exe, "play", str(path), "share"],
                    text=True,
                    input="\n".join(lines) + "\n",
                ).split(),
            )
        )
    )


def report(names, title):
    states, labels = zip(*development())
    masks = np.array([list(m) for m in labels]) == "1"
    groups = defaultdict(list)
    rules = templates(select("full", 2938))
    for i, s in enumerate(states):
        typ = status(s, rules)
        groups[typ].append(i)
        if typ == "neither":
            groups[
                "neither-"
                + ("6-11" if len(s) < 12 else "12-19" if len(s) < 20 else "20+")
            ].append(i)
    rows = []
    scores = []
    for name in names:
        choices = predictions(name, states)
        ok = masks[np.arange(len(states)), choices]
        scores.append(ok)
        for kind, ids in groups.items():
            a, b = scores[0][ids], ok[ids]
            rows.append(
                [
                    name,
                    kind,
                    len(ids),
                    b.sum(),
                    round(100 * b.mean(), 3),
                    (~a & b).sum(),
                    (a & ~b).sum(),
                ]
            )
    table(title, "model stratum n optimal pct gains losses", rows)
    print("\n".join(str(a) for a in rows if a[1] in ("own", "opposite", "neither")))


if __name__ == "__main__":
    report(
        ["raw", "pool", "spread", "contest+", "mixed+", "mixed", "random-spread"],
        "dev-errors",
    )
