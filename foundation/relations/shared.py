"""Use Learn's unchanged experimental native addressing worker as a separate study."""

from base import *
from check import board, signature, legal, win, replay
from audit8 import get as prior
from random import Random
import hashlib, subprocess, tempfile


def corpus():
    paths = {}
    tapes = {}
    for h in range(6):
        for wave in prior(f"tape{h}"):
            for p, z, *_ in wave:
                tapes.setdefault(signature(p[:6]), (p, z))
        g = old(f"compiled{h}")
        for i, (p, *_) in enumerate(old(f"proof{h}")):
            k = signature(p[:6])
            if k in paths:
                continue
            actions, _ = replay(g, i, False, p)
            paths[k] = next(q for q, m in actions.items() if win(q + str(m)))
    return paths, tapes


def make():
    paths, tapes = corpus()
    common = sorted(paths.keys() & tapes.keys())
    Random(3137).shuffle(common)
    size = min(800, len(common))
    print("origins", size, flush=True)
    groups = [
        common[: size * 6 // 10],
        common[size * 6 // 10 : size * 8 // 10],
        common[size * 8 // 10 : size],
    ]
    for name in ("finish", "teacher", "strings"):
        result = []
        for part, keys in enumerate(groups):
            batch = []
            for i, k in enumerate(keys):
                if name == "strings":
                    # Invented tokens. Find the occurrence one place after the marked token.
                    rng = Random(7482 + 5000 * part + i)
                    mark = rng.randrange(6)
                    tokens = [rng.randint(2, 4) for j in range(7)]
                    tokens[mark] = 1
                    f = [[j, 0, v] for j, v in enumerate(tokens)]
                    for j in range(7):
                        batch.append([dict(key=j, facts=f), j == mark + 1])
                    continue
                p, z = tapes[k]
                if name == "finish":
                    p = paths[k]
                f = sorted(
                    [c, y, 1 if v == "XO"[len(p) % 2] else 2]
                    for c, s in enumerate(board(p))
                    for y, v in enumerate(s)
                )
                for a in legal(p):
                    if name == "teacher" and z[int(a)] == -3000:
                        continue
                    batch.append(
                        [
                            dict(key=int(a), facts=f),
                            win(p + a) if name == "finish" else z[int(a)] == max(z),
                        ]
                    )
            result.append(batch)
        yield name, result


def match(rule, o, plan):
    args = [o["key"]] + [sum(t[j] == o["key"] for t in o["facts"]) for j in range(3)]

    def value(x, op):
        y = args[op["arg"]]
        return dict(Read=x, Subtract=x - y, Multiply=x * y, Add=x + y)[op["op"]]

    facts = {(value(x, plan[0]), value(y, plan[1]), c) for x, y, c in o["facts"]}
    return all(tuple(v) in facts for v in rule["tests"])


def assess(parts, g):
    rules = g["rules"]

    def predict(o):
        return next(
            (i for i, r in enumerate(rules) if match(r, o, g["plan"])), len(rules)
        )

    def metrics(z, stop):
        tp = sum(j < stop and y for j, y in z)
        fp = sum(j < stop and not y for j, y in z)
        return [tp - 8 * fp, tp, fp, sum(y for _, y in z), len(z)]

    samples = [[(predict(o), y) for o, y in part] for part in parts[1:]]
    stop = max(range(len(rules) + 1), key=lambda s: metrics(samples[0], s)[0])
    return dict(
        stop=stop, test=metrics(samples[1], stop), all=metrics(samples[1], len(rules))
    )


def run(exe):
    with tempfile.TemporaryDirectory() as td:
        for name, parts in make():
            db = Path(td) / name
            source = hashlib.sha256(json.dumps(parts[:2]).encode()).hexdigest()
            req = dict(
                source=source, prefix=True, fit=parts[0], review=parts[1], extra=[]
            )

            def call(mode, v):
                return json.loads(
                    subprocess.check_output(
                        [exe, mode, db], input=json.dumps(v), text=True
                    )
                )

            z = call("fit", req)
            g = call("inspect", {})
            assert g["pin"] == z["pin"] and g["plan"] == z["plan"]
            a = assess(parts, g)
            print(name, g["plan"], len(g["rules"]), a, flush=True)
            save(
                name,
                dict(graph=g, source=source, trials=len(z["trials"]), assessment=a),
            )


if __name__ == "__main__":
    run(sys.argv[1])
