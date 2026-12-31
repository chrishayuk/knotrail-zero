"""Post-freeze, selected witness interventions and actual strategy tests."""

from policy import *
from audit8 import win, legal
import shutil


def play(f, p, k):
    choices = {}
    leaf = Counter()

    def visit(q, plan):
        n = len(q) - len(p)
        if win(q) or n >= 11 or len(q) == 42:
            leaf[str(n) if n % 2 and win(q) else "unresolved"] += 1
            return
        if n % 2:
            for b in legal(q):
                visit(q + b, plan[1:] if plan.startswith(b) else "")
        else:
            m, s = f.decide(q, k, plan)
            choices[q] = m
            visit(q + str(m), s)

    visit(p, "")
    return dict(plays=choices, leaves=dict(leaf))


def change(h, i, edge, k):
    db, pin, e = graph(h)
    p = bank("roots")[i]
    (key,) = [r for r in e["tactical"] if r[2] == edge]
    with tempfile.TemporaryDirectory(dir=W) as td:
        dest = Path(td) / "copy"
        shutil.copyfile(db, dest)
        edit = op("mutate", dest, pin, dict(kind="remove", id=edge))
        ablated = op("export", dest, edit["pin"])
        assert ablated["tactical"] == [r for r in e["tactical"] if r != key]
        assert ablated["models"] == e["models"] and ablated["plan"] == e["plan"]
        restored = op("history", dest, pin)
        assert e == restored
        with pipe([binary, "base", db, pin]) as base:

            def inspect(exp):
                f = Policy(exp, base)
                a = f.decide(p, k)
                f.close()
                return list(a)

            on, off, back = [inspect(r) for r in (e, ablated, restored)]
            assert on == back
    return dict(h=h, i=i, p=p, rule=key, on=on, off=off, back=back, edit=edit, pin=pin)


if __name__ == "__main__":
    grades = bank("grades")
    roots = bank("roots")
    out = []
    changes = []
    for h in range(6):
        with loadgraph(h) as f:
            for i, (a, decisions, hits) in enumerate(bank("fresh" + str(h))):
                if not hits:
                    continue
                y = grades[str(i)]
                for k in ["priority", "compose"]:
                    m = int(decisions[modes.index(k)])
                    if y[m] <= y[a] or k == "compose" and decisions[0] == str(m):
                        continue
                    p = roots[i]
                    row = dict(h=h, i=i, k=k, grade=y, a=a, m=m)
                    hit = next(
                        (
                            (idx, s)
                            for idx, s in hits
                            if f.rules[idx][1] & (9 if k == "compose" else 1)
                            and len(s) % 2
                            and int(s[0]) == m
                        ),
                        None,
                    )
                    if hit:
                        row["tactic"] = hit
                        row["play"] = play(f, p, k)
                        if k == "priority":
                            row["repeat"] = play(f, p, "fresh")
                        else:
                            changes.append(change(h, i, f.rules[hit[0]][2], k))
                    else:
                        veto = [
                            (j, s)
                            for j, s in hits
                            if f.rules[j][1] & 1 and int(s[0]) == a and len(s) % 2 == 0
                        ]
                        assert veto
                        row["veto"] = veto
                        if len(veto) == 1 and not any("veto" in c for c in changes):
                            c = change(h, i, f.rules[veto[0][0]][2], k)
                            c["veto"] = veto
                            changes.append(c)
                    out.append(row)
        print(h, len(out), flush=True)
    save3("repairs", out)
    save3("edits", changes)
    for row in changes:
        print(row["i"], row["on"], row["off"])
