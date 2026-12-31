"""Small, intentionally selected development fixture for the Learn team."""

from authority import g, out, context, attrs, bindings, expr, probe, apply_worker

if __name__ == "__main__":
    records = []
    for j, (_, pairs) in enumerate(g.load(out / "panel1.gz")):
        for seat, s in enumerate(pairs[5]):
            if len(s) > 1 and context(s[0]) in [3, 11]:
                records.append([j, seat, context(s[0]), s[0][3:7], s[0][1], s[1][1]])
    labels = [[i, int(b > a)] for _, _, i, _, a, b in records if a != b]
    test = apply_worker(labels)
    assert test["selected"] == [["s"]]
    g.write(
        out / "distinction.json",
        dict(
            panel=1,
            fit=5,
            records=records,
            fit_request=dict(
                op="fit",
                search="exhaustive",
                observations=bindings
                + [[attrs(i), expr, 14 if grant else 20] for i, grant in labels],
            ),
            predict_request=dict(
                op="predict",
                pin=test["pin"],
                queries=[[attrs(i), probe] for i in (3, 11)],
            ),
            selected=test["selected"],
            values=[test["values"][i] for i in (3, 11)],
        ),
    )
    print(len(records), labels, test["selected"])
