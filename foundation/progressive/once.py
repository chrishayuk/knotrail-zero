"""Post hoc. Hold the first action that actually differs fixed, then revert to RC1."""

from protocol import *
from analyse import paired, rows


def intervene(s, p, q, seat, rc):
    if p == q:
        return p
    a, b = bytes.fromhex(p), bytes.fromhex(q)
    j = next(i for i, (m, n) in enumerate(zip(a, b)) if m != n)
    assert j % 2 == seat
    result = bytearray(b[: j + 1])
    for m in result:
        s = play(s, m)
    while moves(s):
        m = pick(s, rc) if len(result) % 2 == seat else base(s)
        result.append(m)
        s = play(s, m)
    return result.hex()


def run(k):
    panel = list(rows(k))
    aliases = read(R / f"{k}.json")
    lines = []
    archive = []
    totals = {}
    for name in ["learned", "512"]:
        base_scores = []
        single = []
        whole = []
        for h, arms in enumerate(aliases):
            rc = frozen(h)
            base_scores.append([])
            single.append([])
            whole.append([])
            for j, r in enumerate(panel):
                if j % 64 == 0:
                    guard()
                s = replay(r["root"])
                base_scores[-1].append([])
                single[-1].append([])
                whole[-1].append([])
                lines.append("R " + r["root"])
                for seat, d in enumerate(r["seats"]):
                    a, x, _ = d["games"][arms["rc"]]
                    b, y, _ = d["games"][arms[name]]
                    t = intervene(s, a, b, seat, rc)
                    if t == a:
                        z = x
                    elif t == b:
                        z = y
                    else:
                        end = replay(r["root"] + t)
                        z = sign(margin(end)) * (-1) ** (len(t) // 2 - seat)
                    lines.append(f"G {t} {z*(-1)**seat}")
                    base_scores[-1][-1].append(x)
                    single[-1][-1].append(z)
                    whole[-1][-1].append(y)
                    archive.append([t, z])
        totals[name] = dict(
            first=paired(single, base_scores), further=paired(whole, single)
        )
    subprocess.run(
        [X / "once-ray"], input="\n".join(lines) + "\n", text=True, check=True
    )
    save(R / f"{k}-once.gz", archive)
    save(R / f"{k}-once.json", totals)
    for name, parts in totals.items():
        print(k, name, [p["openings"] for p in parts.values()])


if __name__ == "__main__":
    subprocess.run(
        [
            "rustc",
            "-O",
            "--edition=2021",
            "foundation/novel/independent.rs",
            "-o",
            X / "once-ray",
        ],
        check=True,
    )
    for k in ["one", "two"]:
        run(k)
