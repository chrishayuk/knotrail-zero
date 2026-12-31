from common import *
from protocol import frozen, prefix, excluded, R, P

assert disc


def generate():
    seen = excluded()
    for run in read(R / "training.gz"):
        for paths in run["bands"] + [run["dev"]]:
            for p in paths:
                seen.add(key(replay(p)))
    for k, v in read(R / "exam.gz").items():
        for p in v if k != "local" else [x for sets in v for ps in sets for x in ps]:
            seen.add(key(replay(p)))
    for i in range(0, 256, 32):
        for row in read(R / f"role-{i}.gz"):
            seen.add(key(replay(row["root"])))

    def pairs(n, seed):
        rng = Random(seed)
        return [sample(rng, 8 + 8 * (i % 2), seen) for i in range(n)]

    for h in range(6):
        data = dict(
            train=roots(512, Random(973100 + h), 40, 43, seen, True),
            private=pairs(64, 973200 + h),
            check=roots(128, Random(973300 + h), 40, 43, seen, True),
        )
        save(Z / f"o-train{h}.gz", data)
    for i in range(3):
        save(Z / f"o-test{i}.gz", pairs(256, 973500 + i))
    save(Z / "guided.gz", pairs(128, 973700))


def fixed(h):
    ss = read(Z / f"o-train{h}.gz")
    rc = frozen(h)

    def teacher(s):
        return pick(s, rc)

    for kind in ("train", "check"):
        path = Z / f"o-{kind}-lines{h}.gz"
        if path.exists():
            continue
        t = time.process_time()
        labels = []
        for i, p in enumerate(ss[kind]):
            if i % 64 == 0:
                guard()
            b = replay(p)
            labels.append([label(b, teacher), label(b, base)])
        save(path, labels)
        print(kind, h, time.process_time() - t, flush=True)


if __name__ == "__main__":
    generate()
    print("samples ready", flush=True)
    for h in range(6):
        fixed(h)
