# Exploratory, varying only the coordinate origin within each marked string.
from shared import *


def moved(rows, offset):
    return [
        [
            dict(
                key=o["key"] + offset(j // 7),
                facts=[[x + offset(j // 7), y, v] for x, y, v in o["facts"]],
            ),
            a,
        ]
        for j, (o, a) in enumerate(rows)
    ]


def study(exe):
    strings = next(ps for key, ps in make() if key == "strings")
    diverse = [moved(xs, lambda i: (13 * i) % 17) for xs in strings]
    shifted = moved(strings[-1], lambda i: 20 + (13 * i) % 17)
    out = {}
    for label, src in [("fixed", strings), ("varied", diverse)]:
        if label == "fixed":
            g = get("strings")["graph"]
        elif exe:
            with tempfile.TemporaryDirectory() as td:
                db = Path(td) / label
                req = dict(
                    source=hashlib.sha256(json.dumps(src[:2]).encode()).hexdigest(),
                    prefix=True,
                    fit=src[0],
                    review=src[1],
                    extra=[],
                )
                subprocess.check_output(
                    [exe, "fit", db], input=json.dumps(req), text=True
                )
                g = json.loads(
                    subprocess.check_output([exe, "inspect", db], input="{}", text=True)
                )
        else:
            g = get("shift")[label]["graph"]
        controls = {}
        for key, rows in [
            ("zero", strings[2]),
            ("relocated", shifted),
            (
                "rename_other",
                [
                    [
                        dict(
                            key=o["key"],
                            facts=[
                                [x, y, v if v == 1 else v + 9] for x, y, v in o["facts"]
                            ],
                        ),
                        a,
                    ]
                    for o, a in shifted
                ],
            ),
            (
                "conceal",
                [
                    [dict(key=o["key"], facts=[[x, y, 2] for x, y, v in o["facts"]]), a]
                    for o, a in shifted
                ],
            ),
        ]:
            controls[key] = assess([[], src[1], rows], g)["test"]
        out[label] = dict(graph=g, controls=controls)
        print(label, g["plan"], len(g["rules"]), controls, flush=True)
    save("shift", out)


if __name__ == "__main__":
    study(sys.argv[1] if len(sys.argv) > 1 else None)
