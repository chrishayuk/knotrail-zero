"""Replay an acquired experimental policy from a fresh Learn import."""

from game import *
from model import decision
from cases import square
import sys, tempfile, time, argparse

sys.path.insert(0, "foundation/alpha")
from consumer import reopen, use


def restore(h, directory):
    archive = read(out / f"history{h}.gz")
    cold = reopen(directory / f"fit{h}", archive["records"])
    assert cold == archive["view"]
    assert cold["pin"] == archive["stages"][-1]["pin"]
    chain = [
        use(r, r["scope"])["trial"]["spec"] if r["execute"] else None
        for r in cold["rows"]
    ]
    frozen = read(out / ("frozen.gz" if h < 6 else "refits.gz"))[h % 6]["main"]
    assert chain == frozen
    return chain, cold["pin"]


def choose(s, chain):
    if not moves(s):
        return None
    if len(moves(s)) == 1:
        return moves(s)[0]
    return decision(s, chain)


def review(directory):
    totals = []
    for h in range(12):
        chain, pin = restore(h, directory)
        roots = read(out / ("exam.json" if h < 6 else "confirm.json"))
        index = read(out / ("index.json" if h < 6 else "confirm-index.json"))[
            "aliases"
        ][h % 6]["main"]

        def one(i, k):
            return read(out / f'{"new-" if h>=6 else ""}ends{i}-{k}.gz')

        rows = [r for j in range(2) for k in range(8) for r in one(j, k)]
        assert [r["path"] for r in rows] == [
            p for panel in roots for p in panel["ends"]
        ]
        states = [replay(bytes.fromhex(r["path"])) for r in rows]
        timing = {}
        for name in ["A", "main"]:
            moves.cache_clear()
            obs.cache_clear()
            direct.cache_clear()
            before = time.process_time_ns()
            answers = [choose(s, chain if name == "main" else []) for s in states]
            timing[name] = (time.process_time_ns() - before) / len(rows) / 1000
            assert answers == [
                bytes.fromhex(
                    (r["refs"]["A"] if name == "A" else r["players"][index])[0]
                )[0]
                for r in rows
            ]
        totals.append([timing["A"], timing["main"], len(encode(chain))])
    print(
        "6144 root decisions per arm matched. Mean CPU microseconds for A, Python-adapted primary, bytes of numeric scoring tables",
        *[round(sum(z) / len(z), 2) for z in zip(*totals)],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fit", type=int, choices=range(12), default=6)
    parser.add_argument("--review", action="store_true")
    parser.add_argument(
        "--moves", help="legal move history, two hex digits per square, A1=00, pass=40"
    )
    parser.add_argument(
        "--board", type=int, default=70, choices=range(512), metavar="0..511"
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        if args.review:
            review(Path(t))
        else:
            h = args.fit
            chain, pin = restore(h, Path(t))
            p = (
                args.moves
                if args.moves is not None
                else read(out / "confirm.json")[args.board // 256]["ends"][
                    args.board % 256
                ]
            )
            s = replay(bytes.fromhex(p))
            print("fit", h, "pin", pin)
            for name, c in [("Direct A", []), ("NOVEL", chain)]:
                m = choose(s, c)
                print(name, "terminal" if m is None else square(m))
