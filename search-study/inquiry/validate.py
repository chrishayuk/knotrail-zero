"""Cross-check the source decisions, independent exact outcomes and data boundaries."""

from evidence import out, archive
from queries import from_batch, Address, names, choose
from rollouts import parse
from inspect_pair import witness
from inspect_inquiry import sample
from late import values
from verify_judgement import board
from games import replay
from rounds import state
from compare import sym
import json
import numpy as np


def verify():
    cases = sample()
    blocks = {sym(*state(b, 1)) for b in witness()}
    for path in ["practice-0", "practice-1", "practice-2", "new", "repeat"]:
        seen = set()
        for line in (out / f"{path}.txt").read_text().splitlines():
            b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(line)])
            key = sym(*state(b, s))
            assert key not in seen and key not in blocks and len(b) == 58
            seen.add(key)
        blocks.update(seen)
    for k in range(3):
        for line in archive.prior.lines(f"experience-{k}.gz"):
            data = list(map(int, line.split()))
            x, y = data[2:4]
            if len(data) >= 8 and (x | y).bit_count() < 60:
                assert sym(x, y) not in blocks
        q = from_batch(Address(k, list(cases)))
        votes = choose(q, "othello", k)
        assert votes.shape == (len(names), len(cases))
        for j, (_, _, us, h, a) in enumerate(cases.values()):
            if us and h == k:
                assert q.moves[j, 0] == a
    demos = json.loads((out / "interventions.json").read_text())
    for x in demos.values():
        start = x["board"]
        b = board(tuple(start))
        raw = values(8, b, 1, set(range(64)) - b.keys())
        assert raw == {int(i): v for i, v in x["wdl"].items()}
        assert (
            x["score"] > x["cut"]
            and x["changed"] <= x["cut"]
            or x["score"] <= x["cut"]
            and x["changed"] > x["cut"]
        )
    for name in ["repeat", "new"]:
        for j, (line, y) in enumerate(
            zip(
                (out / f"{name}.txt").read_text().splitlines(),
                parse(f"{name}-values.gz"),
                strict=True,
            )
        ):
            if j % 53:
                continue
            b, s = replay(8, [a if a < 64 else -1 for a in bytes.fromhex(line)])
            assert y == values(8, b, s, set(range(64)) - b.keys())
    for path in out.glob("*.json"):
        if path.stem in ("trace", "interventions"):
            continue
        for cfg in json.loads(path.read_text()).values():
            assert (
                np.shape(cfg["rules"]) == (24, 7)
                and len(cfg["w"]) == 24
                and len(cfg["prior"]) == 32
            )
    print(
        "Source decisions, board separation, scripts and independent exact checks passed."
    )


if __name__ == "__main__":
    verify()
