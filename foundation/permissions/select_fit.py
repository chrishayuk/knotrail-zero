"""Freeze development choices before generating the private qualification games."""

from generate import digest, run, load, write, out, models
from permission_scores import final, refs, ids, caps, summary, pin, games, frontier


def nominate(rows):
    def fit(i):
        seqs = [s for row in rows for s in row[1][i]]
        points = [[t, *f[3:7]] for s in seqs for t, f in enumerate(s[:-1]) if t]
        tests = []
        for j, col in enumerate(zip(*points)):
            vals = sorted(col)
            for cut in sorted({vals[len(vals) * q // 8] for q in range(8)}):
                tests.extend([[j, cut, above] for above in [False, True]])

        def score(r):
            return sum(games(rows, [i, r]))

        winner = max(tests, key=score) if tests else 1
        return dict(rule=winner, net=score(winner), tested=len(tests))

    learned = [fit(i) for i in ids]
    choices = []
    for r in refs:
        menu = [[i, c] for c in caps for i in r] + [[i, learned[i]["rule"]] for i in r]
        choices.append(max(menu, key=lambda p: sum(games(rows, p))))
    return dict(
        pin=digest(pin),
        dev=digest(rows),
        learned=learned,
        nominees=choices,
        terminal_stop=[[i, learned[i]["rule"]] for i in final],
    )


def screen(dev, private):
    programs, _ = models()
    records = []
    for h, p in enumerate(dev["nominees"]):
        result = summary(private, [p])
        admitted = p[0] != 0 and result["score"][1] > 50
        records.append(
            dict(
                history=h,
                final=final[h],
                nominee=p,
                dependencies=digest(programs[p[0]]),
                private=result,
                accepted=admitted,
                deployed=p if admitted else [0, 0],
            )
        )
    return dict(
        scope=dict(
            source=pin,
            development=digest(dev),
            private=digest(private),
            objective="paired Othello score vs VALUE 1 on 8/16-ply starts, 95% lower bound > 50%",
            applicability="16..40 empty, two different moves, on own turns only",
            authority="switch to runner-up, only under the recorded permission",
            repetition="count actual switches per game, stop irrevocably on reaching cap or stop condition",
            continuation="VALUE 1 after stop, and whenever no switch, feedback from actual moves",
            compatibility="one prefix on frozen Foundation 1 Direct alone vs Foundation 1 Direct",
            requalify="any change of source, model, dependencies, opponent, objective, scope, permission or continuation",
            promotion=False,
        ),
        histories=records,
    )


if __name__ == "__main__":
    rows = load(out / "panel0.gz")
    assert load(out / "frontier.json") == frontier(rows)
    dev = nominate(rows)
    write(out / "choices.json", dev)
    print("frozen", dev["nominees"])
    run(1)
    decision = screen(dev, load(out / "panel1.gz"))
    write(out / "qualification.json", decision)
    print("accepted", [h["history"] for h in decision["histories"] if h["accepted"]])
