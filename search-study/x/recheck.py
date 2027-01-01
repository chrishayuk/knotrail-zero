"""Reconstruct the demonstration and check determinism, private routes and boundary cases."""

from replicate import rep, train
from branches import study, decide
from inputs import read, out
from reconstruct import restore
from splice import dst, acquire
from timing import schedules


def gates():
    assert [len(schedules(k)) for k in range(6)] == [1, 9, 28, 35, 15, 1]
    scores = {"defer": [2] * 32, "defer+": [2] * 32}
    held = decide(0, "defer", {}, scores, None)
    assert held["take"] is None and held["offer"] == "suspended"
    scores["waiting"] = [4] * 16 + [2] * 16
    assert decide(1, "defer", {}, scores, held)["take"] is None
    scores["waiting"][-1] = 3
    assert decide(1, "defer", {}, scores, held)["take"] == 0


if __name__ == "__main__":
    gates()
    h = 0
    assert study(h)[0] == read(out / "study-0.gz")
    items = restore(h, True)
    assert items["entry"] == items["defer9"] and items["entry"] != items["defer10"]
    print(
        "All ten offers, native graph pins and private continuations reproduced",
        flush=True,
    )
    rows = read(dst / "splice-0.gz")
    assert acquire(h, [r["roots"] for r in rows]) == rows
    print("Transplants and reopenings reproduced", flush=True)
    assert train(h, read(rep / "input-0.gz")) == read(rep / "run-0.gz")
    print("Repeated stream and all timing paths reproduced")
