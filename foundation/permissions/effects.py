"""Post hoc paired contrasts and mechanism checks. Zero-based placement ply includes passes."""

from generate import load, out, write
from permission_scores import paired, games, stats, refs, final, caps
from collections import Counter
from statistics import mean


def analyse(rows, terminal):
    top = []
    changes = []
    for i in terminal:
        one = games(rows, [i, 1])
        rep = games(rows, [i, "repeat"])
        changes.append([a - b for a, b in zip(paired(one), paired(rep))])
        top.extend(s for row in rows for s in row[1][i])

    def transition(a, b):
        return dict(
            eligible=sum(len(s) > a + 1 for s in top),
            counts={
                str((x, y)): n
                for (x, y), n in sorted(
                    Counter((s[a][1], s[b][1]) for s in top if len(s) > a + 1).items()
                )
            },
        )

    return dict(
        once_less_repeat_pp=stats(list(map(mean, zip(*changes)))),
        by_fit=[round(100 * mean(x), 4) for x in changes],
        first=transition(0, 1),
        second=transition(1, 2),
        later=transition(1, -1),
        after_two=transition(2, -1),
        curve=[
            mean((s[min(c, len(s) - 1)][1] + 1) * 50 for s in top)
            for c in range(max(len(s) for s in top))
        ],
    )


def tables():
    a, b = [load(out / f"panel{j}.gz") for j in (2, 3)]
    x, y = [load(out / f"seed{k}.gz") for k in (7, 8)]
    report = dict(frozen=analyse(a + b, final), fresh=analyse(x + y, range(1, 7)))
    result = load(out / "assessment.json")["parts"]
    # First-panel oracle applied to second. Descriptive only.
    cross = []
    for r in refs:
        i, c = max(
            ((i, j) for j in range(len(caps)) for i in r),
            key=lambda p: result[0]["oracle"]["scores"][p[0]][p[1]],
        )
        cross.append([i, caps[c], *[p["oracle"]["scores"][i][c] for p in result[:2]]])
    report["cross"] = cross
    print("first oracle on second", mean(r[-1] for r in cross))
    for label, z in list(report.items())[:2]:
        print(label, z)
    write(out / "effects.json", report)


if __name__ == "__main__":
    tables()
