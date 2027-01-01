from shared import *
from examine import rival


def main():
    lab = Path(os.getenv("RC2_ARENA", "../foundation-learn/work/long"))
    roots = fresh(256, 1001201)
    rows = []
    with rival() as net, pipe([lab / "cup-c4"]) as cup, pipe([H / "guide"]) as guide:

        def pick(p, s):
            a, n, cpu = cup(f"1 4096 0 0 {p}")
            assert n == "4096"
            return int(a)

        for i in range(0, 256, 16):
            check()
            f = H / f"long{i}.gz"
            if not f.exists():
                write(
                    f,
                    games(
                        roots[i : i + 16],
                        pick,
                        lambda p, s: max(moves(s), key=net(p).__getitem__),
                    ),
                )
            rows += read(f)
        parity = games(
            roots,
            lambda p, s: int(guide("256 " + p)[0]),
            lambda p, s: max(moves(s), key=net(p).__getitem__),
        )
        assert parity == read(O / "teacher.gz")["games"]["guided"]
        write(O / "long.gz", rows)
        print(ci(points(rows)))


if __name__ == "__main__":
    main()
