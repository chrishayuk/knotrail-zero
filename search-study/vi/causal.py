"""Retrospective paired interventions on certified D terms. No update is fitted."""

from measure import load, out
from examine import batch
from data import put
from inspect_case import evaluate
from depth_check import diff, explain


def margin(worlds, base, moves, ts):
    v = []
    for row in worlds:
        s = evaluate(row["board"], row["side"], base, ts)
        a, b = moves
        v.append(s[b][0] - s[a][0] - s[b][1] + s[a][1])
    return v


def changes(rows):
    metrics = {}
    for key, observations in rows.items():
        events = {name: [] for name in ("root", "lose", "gain", "lower", "higher")}
        for i, (a, b) in enumerate(zip(rows["original"], observations, strict=True)):
            if a[0] != b[0]:
                events["root"].append(i)
            if a[1] != b[1]:
                events["lower" if a[1] > b[1] else "higher"].append(i)
                if max(a[1], b[1]) == 1:
                    events["lose" if a[1] > b[1] else "gain"].append(i)
        metrics[key] = events
    return metrics


def main():
    evidence = {}
    boards = [(a, b) for _, a, b in load("end.json.gz")]
    for d in load("certificates.json.gz"):
        k = d["k"]
        tag = f"{k}-{d['node']}"
        if tag in evidence:
            continue
        chain = explain(d)
        ts = load(f"run-{k}-D-32.json.gz")[-1]["terms"]
        offered = {"original": ts}
        for n in chain["dependency"]:
            idx = next(i for i, r in enumerate(ts) if r[0] == n)
            variant = [v[:] for v in ts]
            variant[idx][5] = 0
            offered[f"mute-{n}"] = variant
            if ts[idx][3] >= 0:
                variant = [v[:] for v in ts]
                variant[idx][3:5] = [-1, 0]
                offered[f"bypass-{n}"] = variant
        contrasts = {
            name: diff(margin(chain["worlds"], (k + 1) % 3, d["moves"], model))
            for name, model in offered.items()
        }
        assert contrasts["original"] == d["total"]
        raw, _ = batch(k, offered, "prove", boards)
        check = load(f"proof-{k}.gz")
        j = 2 * check["names"].index("D.10")
        results = {name: [] for name in offered}
        for line, (moves, record) in zip(raw, check["rows"], strict=True):
            left, right = line.split("|")
            assert list(map(int, left.split())) == moves
            values = list(map(int, right.split()))
            assert values[:2] == record[j : j + 2]
            for i, key in enumerate(offered):
                results[key].append(values[i * 2 : i * 2 + 2])
        events = changes(results)
        evidence[tag] = dict(contrasts=contrasts, events=events, values=results)
        key = "mute-" + str(d["node"])
        print(
            tag,
            contrasts,
            {
                key: [len(ids) for ids in ev.values()]
                for key, ev in events.items()
                if k == 6 or key == f"mute-{d['node']}"
            },
        )
    put(out / "causal.json.gz", evidence)


if __name__ == "__main__":
    main()
