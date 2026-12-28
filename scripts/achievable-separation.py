"""Audit recorded root separation without opening any exam or solver labels.

Connect Four boards use one byte per row, with the low seven bits occupied.
The independent reflection table acts on rows, including zero padding bytes.
"""
from hashlib import file_digest
from pathlib import Path
from struct import iter_unpack, pack

studies = ["achievable", "realise", "handoff", "handoff-replica"]
seeds = [1, 2, 3, 101, 102, 103]
mirror = bytes(int(f"{row & 127:07b}"[::-1], 2) for row in range(256))


def roots(path):
    with path.open() as f:
        for line in f:
            mine, theirs = map(int, line.split())
            raw = pack(">QQ", mine, theirs)
            assert not (mine & theirs or (mine | theirs) & ~0x7f7f7f7f7f7f)
            yield min(raw, raw.translate(mirror))


def mask(study):
    data = (Path("work") / study / "mask").read_bytes()
    last = None
    for pair in iter_unpack("<QQ", data):
        assert last is None or last < pair
        last = pair
        yield pair


def digest_list(name):
    for line in name.read_text().splitlines():
        expected, path = line.split(maxsplit=1)
        with open(path, "rb") as f:
            if file_digest(f, "sha256").hexdigest() != expected:
                raise ValueError(path)


def additions(study, names):
    group = set()
    for stage, n in names:
        current = set()
        for s in seeds:
            data = list(roots(Path("work") / study / f"{stage}-{s}"))
            assert n == len(set(data)) == len(data)
            current.update(data)
        assert current.isdisjoint(group)
        group.update(current)
        print(study, stage, "records", n*6, "distinct", len(current))
    return group


def audit():
    for study in studies:
        digest_list(Path("results") / study / "exclusions.sha256")
    digest_list(Path("results/handoff-replica/calibration.sha256"))
    historical = set()
    for s in seeds:
        historical.update(roots(Path("work/specialise") / f"teacher-{s}-500/boards"))
    initial = len(historical)
    for pair in mask(studies[0]):
        historical.discard(pack(">QQ", *pair))
    assert not historical
    print("Historical qualification sources in first mask", initial)
    stages = [[("fit", 32000), ("sixth", 32000), ("allocation", 8192)],
              [("lessons", 80000)], [],
              [(f"{name}/{kind}", n) for name in ["a", "b"]
               for kind, n in [("sixth", 32000), ("lessons", 80000)]]]
    for i, (study, names) in enumerate(zip(studies, stages, strict=True)):
        added = additions(study, names)
        folder = Path("results") / study
        panels = len((folder / "streams.txt").read_text().split())
        ledger = (folder / "draws.txt").read_text().splitlines()[1:]
        before = 0
        if i + 1 < len(studies):
            # Merge the sorted masks. Every old element and every lesson must
            # occur exactly once in the next mask. Only spent boards remain.
            src = mask(study)
            old = next(src)
            extra = 0
            for pair in mask(studies[i+1]):
                key = pack(">QQ", *pair)
                if old == pair:
                    assert key not in added
                    before += 1
                    old = next(src, None)
                elif key in added:
                    added.remove(key)
                    before += 1
                else:
                    extra += 1
            assert old is None and not added and extra == 600 * panels
        else:
            before = len(added)
            for pair in mask(study):
                assert pack(">QQ", *pair) not in added
                before += 1
        assert ledger == [f"{j} {before+j*600} {before+(j+1)*600}" for j in range(panels)]
        print(study, "before draws", before, "after", before + 600*panels)


if not __debug__:
    raise RuntimeError("This audit requires Python assertions")
audit()
