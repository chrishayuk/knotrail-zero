from common import out, here, load, write
from repair_exam import heldout, fresh, mark, proof
from evidence import Random, pair
from repair_witness import panel

seen = heldout()
for j in (0, 1):
    for path in load(out / f"roots{j}.json"):
        mark(seen, path, True)
rng = Random(9664019)
probes = Random(9664020)
boards = [fresh(rng, seen, 54) for _ in range(512)]
data = dict(
    paths=[p for p, b in boards],
    signals=[dict(y=pair("o", b, p, probes)) for p, b in boards],
    models={},
    proofs={},
)
for mode in ("A", "B"):
    streams = [proof(b, p, mode) for p, b in boards]
    data["models"][mode] = dict(
        wins=[i for i, r in enumerate(streams) if r[0]], key=mode
    )
    data["proofs"][mode] = streams
write(out / "panel2.gz", data)
write(here / "panel2.gz", data)
panel(2)
