from qbase import *


def collect(h):
    rows = [r for tape in read(L / f"tape{h}.gz") for r in tape]
    with player(V / "museum", basepin()) as (act, _, _):
        inputs = [(p, act(p, None), scores) for p, scores, *_ in rows]
    raw = "".join(f"{p} {a} {int(max(z)>z[a])}\n" for p, a, z in inputs)
    lines = subprocess.check_output([X / "mine"], text=True, input=raw).splitlines()
    stock = {1: [], -1: []}
    for (p, a, z), row in zip(inputs, lines, strict=True):
        q, *v = row.split()
        assert q == p and group(p) not in blocked
        for i in range(0, len(v), 3):
            n, k, w = int(v[i]), int(v[i + 1]), v[i + 2]
            if w[1] == "!":
                continue
            stock[1 if n > 0 else -1].append([p, a, n, k, w, int(max(z) > z[a])])
    chosen = []
    for d, library in stock.items():
        library.sort(key=lambda x: (-x[5], abs(x[2]), x[0]))
        seen = set()
        for r in library:
            if group(r[0][:6]) not in seen and len(seen) < 128:
                chosen.append(r)
                seen.add(group(r[0][:6]))
    put("proof" + str(h), chosen)
    print(
        h,
        [len(x) for x in stock.values()],
        len(chosen),
        sum(x[3] > 0 for x in chosen),
        sum(len(x[4]) for x in chosen),
        flush=True,
    )


if __name__ == "__main__":
    for h in range(6):
        collect(h)
