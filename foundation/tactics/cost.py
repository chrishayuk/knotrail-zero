"""Core-free timing loop after compilation, input parsing included. Same roots."""

from policy import *
from statistics import median

times = []
for h in range(6):
    with loadgraph(h) as f:
        ps = bank("roots")

        def cost(fn):
            t = time.process_time_ns()
            for p in ps:
                fn(p)
            return (time.process_time_ns() - t) / len(ps) / 1000

        row = dict(
            forest=median(cost(f.f.scores) for _ in range(3)),
            all=median(cost(f.hits) for _ in range(3)),
        )
        times.append(row)
        print(row, flush=True)
(W / "times.json").write_text(json.dumps(times))
