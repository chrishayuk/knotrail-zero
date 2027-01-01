"""One isolated local namespace, reusing the frozen Repair consumer."""

import sys
from pathlib import Path

sys.path.insert(0, "foundation/retain")
import learn_adapter as adapter
from learn_adapter import (
    candidate as candidate,
    train as train,
    check_load as check_load,
    digest as digest,
    load,
    write as write,
)
from repair_exam import observe as observe, heldout
from collect import mark

lab = Path("work/consequences")
dest = Path("foundation/consequences/results")
adapter.lab = adapter.learners.lab = lab
prior = Path("foundation/retain/results")


def exclusion():
    seen = heldout()
    for j in range(3):
        for path in load(Path(f"work/repair2/panel{j}.gz"))["paths"]:
            mark(seen, path)
    for rows in load(prior / "o-lessons.gz").values():
        for r in rows:
            mark(seen, bytes.fromhex(r["id"]))
    for j in range(2):
        for path in load(prior / f"o{j}.gz")["paths"]:
            mark(seen, path)
    for r in load(prior / "ladder.gz"):
        mark(seen, r["root"])
    for i in range(128):
        mark(seen, load(Path(f"work/repair2/game-renew-{i}.gz"))["root"])
    return seen
