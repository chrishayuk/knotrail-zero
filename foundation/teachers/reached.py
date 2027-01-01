"""Post hoc assessment only. Same decisions made by frozen Direct against native ARENA."""

from shared import *


def main():
    data = read(O / "teacher.gz")
    paths = [
        p + seq[:i]
        for p, pair in zip(data["roots"], data["games"]["direct"], strict=True)
        for seat, (seq, _) in enumerate(pair)
        for i in range(seat, len(seq), 2)
    ]
    asks = sorted(set(paths))
    conv = lambda p: "".join(str(int(c) + 1) for c in p)
    book = os.getenv("DIRECT_BOOK", "../../work/crossover/7x6.book")
    out = {}
    with pipe([H / "search"]) as ask:
        for i in range(0, len(asks), 256):
            check()
            f = H / f"reached{i}.gz"
            batch = asks[i : i + 256]
            if not f.exists():
                raw = subprocess.check_output(
                    ["work/rc2/pons", "-a", "-w", "-b", book],
                    input="\n".join(map(conv, batch)) + "\n",
                    text=True,
                    timeout=270,
                )
                rows = {}
                for p, line in zip(batch, raw.splitlines(), strict=True):
                    state, *values = line.split()
                    assert state == conv(p) and len(values) == 7
                    scores = [None if v == "-1000" else sign(int(v)) for v in values]
                    pred = [
                        arg(list(map(int, ask(f"{d} 0 {p}")))[:7]) for d in (10, 12)
                    ]
                    rows[p] = [scores, *pred]
                write(f, rows)
            out.update(read(f))
            print(len(out), len(asks), flush=True)
    write(O / "reached.gz", out)


if __name__ == "__main__":
    main()
