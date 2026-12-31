from check import *
import subprocess


def run():
    rows = []
    questions = []
    sources = []
    for h in range(6):
        g = load("compiled" + str(h))
        proofs = load("proof" + str(h))
        for tag, ps, values in [
            ("sample", load("roots"), enumerate(load(f"sample{h}"))),
            ("rep", load("rep"), load(f"rep{h}").items()),
        ]:
            for idx, (a, v, hits) in values:
                i = int(idx)
                p = ps[i]
                for k, r in hits:
                    _, head, deny, quiet = g["rules"][k]
                    if not quiet:
                        continue
                    m = lambda j: 6 - j if r else j
                    pos = p + ("" if deny < 0 else str(m(deny)))
                    q = pos + str(m(g["strategy"][head][0]))
                    if win(q) or any(win(q + x, True) for x in legal(q)):
                        continue
                    questions.append(q + " " + str(abs(proofs[k][2]) - 1))
                    rows.append(
                        dict(
                            h=h, tag=tag, i=i, p=p, k=k, mirror=r, q=q, old=a, new=v[0]
                        )
                    )
                    sources.append(p)
    lines = subprocess.check_output(
        ["work/quiet/responses"], input="\n".join(questions) + "\n", text=True
    ).splitlines()
    forcing = subprocess.check_output(
        ["work/tactics/extract"], input="\n".join(sources) + "\n", text=True
    ).splitlines()
    for row, line, f in zip(rows, lines, forcing, strict=True):
        bits = line.split()
        row["common"] = int(bits[-1])
        row["answers"] = {k: int(m) for k, m in (s.split(":") for s in bits[:-1])}
        row["forcing"] = f.split()[1:]
    save("response", rows)
    print(len(rows), sum(not x["common"] for x in rows))
    for r in rows:
        if r["i"] in [3787, 19071, 23041, 7875]:
            print(r)


if __name__ == "__main__":
    run()
