"""Measure the additional static path only, on cached incumbent decisions."""

from runner import *
from statistics import median
from time import process_time_ns as now


def measure():
    timing = []
    for h in range(6):
        with reopen(h) as (g, f):
            ix = index_program(g)
            calls = [(p, *f(p)[1:]) for p in getq("roots")]
            tests = []
            for j in range(4):
                t = now()
                decisions = [
                    choose_step(g, recognise(ix, p), a, z, m, "combined")[0]
                    for p, a, z, m in calls
                ]
                dur = now() - t
                assert decisions == [d[0] for a, d, hits in getq(f"sample{h}")]
                tests.append(dur / len(calls) / 1000)
            timing.append(round(median(tests[1:]), 3))
    print(timing)
    if "--record" in sys.argv:
        put("timings", timing)


if __name__ == "__main__":
    measure()
