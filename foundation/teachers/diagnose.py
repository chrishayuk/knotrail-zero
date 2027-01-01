from paths import *


def audit():
    rows = timeline()
    branches = []
    for h, routes in enumerate(get("routes")):
        c = Counter()
        for (p, y, b, old, _, deep, _), (a, r, g, m), final in zip(
            rows, routes, get("replay" + str(h))["deep"], strict=True
        ):
            assert m == final
            if y[old] != b == y[deep]:
                c["n"] += 1
                c["ranked_first"] += y[a] == b
                c["runner_only"] += y[a] != b == y[r]
                c["neither"] += y[a] != b and y[r] != b
                c["guarded"] += y[g] == b
                c["deferred_loss"] += y[g] == b != y[m]
                c["deferred_gain"] += y[g] != b == y[m]
                c["played"] += y[m] == b
                c["same_teacher_move"] += m == deep
            c["raw_correct"] += y[a] == b
            c["guard_correct"] += y[g] == b
            c["final_correct"] += y[m] == b
        assert c["n"] == 218
        branches.append(dict(c))
    d = {k: mean(x[k] for x in branches) for k in branches[0]}
    rechecks = Counter()
    for i, scores in get("rechecks"):

        def choice(z):
            return max((3, 2, 4, 1, 5, 0, 6), key=z.__getitem__)

        k = choice(list(map(sum, zip(*scores))))
        y = exam[i][-1]
        good = best[i]
        a = actions["guided"][i]
        rechecks["n"] += 1
        rechecks["unanimous"] += len(set(map(choice, scores))) == 1
        rechecks["guided"] += y[a] == good
        rechecks["recheck"] += y[k] == good
        rechecks["ten"] += y[actions["ten"][i]] == good
        rechecks["fixed"] += y[a] != good == y[k]
        rechecks["lost"] += y[a] == good != y[k]
    print(d, dict(rechecks))
    path = root / "mechanism.json"
    data = dict(rechecks=dict(rechecks), mean=d, histories=branches)
    if path.exists():
        assert json.loads(path.read_text()) == data
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    audit()
