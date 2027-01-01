from taclib import *


def traces(h):
    roots = tapes(h)
    lines = subprocess.check_output(
        [W / "extract"], input="\n".join(roots) + "\n", text=True
    ).splitlines()
    assert len(lines) == len(roots)
    out = []
    with player(V / "museum", basepin()) as (f, _, _):
        for p, line in zip(roots, lines, strict=True):
            q, *proofs = line.split()
            assert p == q and group(p) not in blocked
            if proofs:
                out.append([p, f(p, None), proofs])
    save3("mined" + str(h), out)
    print(
        h,
        len(out),
        Counter(len(s) for _, _, z in out for s in z),
        len(set(normal(s) for _, _, z in out for s in z)),
        flush=True,
    )


if __name__ == "__main__":
    for h in range(6):
        traces(h)
