"""Independent strategy check, complete reply trees and finite-horizon statements."""

from audit8 import *
from functools import lru_cache

win = lru_cache(180000)(win)


def verify(p, t, limit):
    seen = set()
    leaves = Counter()

    def visit(q):
        n = len(q) - len(p)
        if win(q) or len(q) == 42 or n >= limit:
            leaves[str(n) if n % 2 and win(q) else "failure"] += 1
            return
        if n % 2:
            for m in legal(q):
                visit(q + m)
        else:
            seen.add(q)
            c = str(t[q])
            assert c in legal(q)
            visit(q + c)

    visit(p)
    assert seen == set(t)
    return leaves


def run():
    t = get("tactical")
    sample = get("transfer")
    five = get("execution")
    rows = []
    for h, case in enumerate(five):
        k = get(f"suffix{h}")
        keys = {tuple(s["offset"]) for s in get(f"fragment{h}")["calls"]}
        cohort = {
            sample["roots"][j]: ans[h]
            for j, hits, ans in sample["matches"]
            if any(tuple(b) in keys for _, b in hits)
        }
        assert set(cohort) == set(k["guarded"])
        for p, x in k["guarded"].items():
            assert x["plays"][p] == cohort[p]
            assert x["complete"] == ("failure" not in verify(p, x["plays"], 5))
        checkpoints = []
        for i, (c, x, y) in enumerate(
            zip(t["cases"], case["observed"], k["full"], strict=True)
        ):
            p = c["line"]
            assert x["plays"][p] == c["choices"][h]
            assert x["complete"] == ("failure" not in verify(p, x["plays"], 5))
            if not y:
                assert c["choices"][h] == c["old"]
                checkpoints.append(None)
                continue
            assert x["plays"].items() <= y["plays"].items()
            v = verify(p, y["plays"], 42)
            assert dict(v) == y["leaves"]
            checkpoints.append(
                dict(
                    five=x["complete"],
                    guard=k["guarded"][p]["complete"],
                    leaves=sum(v.values()),
                    failure=v["failure"],
                    max=max(int(n) for n in v if n != "failure"),
                )
            )
        rows.append(
            dict(
                cases=checkpoints,
                triggered=len(cohort),
                five=sum(x["complete"] for x in k["guarded"].values()),
            )
        )
    x = five[1]
    c = t["cases"][1]
    p = c["line"]
    assert x["restored"] == get("fragment1")["pin"]
    assert x["edge"] == 10025620 and x["withdrawn"][1]["plays"][p] == c["old"] == 2
    assert x["observed"][1]["plays"][p] == 4 and rows[1]["cases"][1]["five"]
    return rows


if __name__ == "__main__":
    a = run()
    s = json.dumps(a, sort_keys=True, indent=2) + "\n"
    if "--record" in sys.argv:
        (L / "continuation.json").write_text(s)
    else:
        assert s == (L / "continuation.json").read_text()
    z = [j for x in a for j in x["cases"] if j]
    print(
        len(z),
        sum(x["five"] for x in z),
        sum(x["guard"] for x in z),
        sum(x["leaves"] for x in z),
        max(x["max"] for x in z),
        sum(x["failure"] for x in z),
        sum(x["five"] for x in a),
        sum(x["triggered"] for x in a),
    )
