"""Fresh test on the one surviving address, with and without its neighbours."""

from lattice import read, put, key, samples, out, offer, original_wins, interval, cpu
from xi_fresh import prior
from xi_learn import restrict, folder
from xi_stress import dest, gain
from branches import arena
from examine import prove
import check_wins

test = out / "address"
test.mkdir(exist_ok=True)


def run():
    t = cpu()
    h, j = 11, 7
    terms, b, _, _ = offer(h, j)
    assert [i for i, v in enumerate(b) if v[1:3] == [7, 24]] == [0, 1, 4]
    seen = prior()
    for d in [out, folder, dest]:
        for f in [d / "end.json.gz", *d.glob("direct-*.gz")]:
            for _, a, c in read(f):
                assert key(a, c) not in seen
                seen.add(key(a, c))
    roots = samples(True, 8192, 137000000, seen)
    starts = samples(False, 1024, 138000000, seen)
    put(test / "end.json.gz", roots)
    put(test / "starts.gz", starts)
    items = dict(entry=terms)
    for m in range(1, 256):
        if m & 236 in (0, 236):
            items[str(m)] = restrict(terms, b, m)
    assert len(items) == 16
    prove(h, items, test)
    p = read(test / "proof-11.gz")
    g = arena(h, items, starts)
    put(test / "play.gz", g)
    base = original_wins(p, "entry")
    data = {}
    for name in items:
        mask = int(name) if name != "entry" else 0
        w = original_wins(p, name)
        a, l = gain(base, w)
        data[name] = dict(
            dose=sum(v[-1] for i, v in enumerate(b) if mask & (1 << i) & 19),
            gains=a,
            loss=l,
            held=base.bit_count() - l,
            score=interval([25 * v for v in g["scores"][name]]),
        )
        print(name, data[name], flush=True)
    put(test / "summary.json", data)
    check_wins.out = test
    v = check_wins.verify(h, roots, "entry", "1", items)
    assert len(v["roots"]) == data["1"]["loss"] + data["1"]["gains"]
    put(test / "paths.gz", v)
    if not (test / "time.json").exists():
        put(test / "time.json", cpu() - t)


if __name__ == "__main__":
    run()
