"""Local end-to-end timing on the same recorded 8–19 stone states."""

from runtime import player, V, Z2
import gzip, json, time, resource
from statistics import median


def load(name):
    return json.loads(gzip.decompress((Z2 / (name + ".gz")).read_bytes()))


def cpu():
    return sum(u.ru_utime + u.ru_stime for u in (
        resource.getrusage(resource.RUSAGE_SELF),
        resource.getrusage(resource.RUSAGE_CHILDREN)))


if __name__ == "__main__":
    rows = [r[0] for r in load("positions")]
    paths = [(V / "museum", (V / "pin").read_text()),
             (V / "player0", load("pin0")["pin"])]
    for path, pin in paths:
        start = cpu()
        with player(path, pin) as (act, _, _):
            elapsed = []
            for _ in range(5):
                t = time.perf_counter()
                out = bytes(act(s, None) for s in rows)
                elapsed.append((time.perf_counter() - t) * 1e6 / len(rows))
                if len(elapsed) == 1:
                    expected = out
                assert out == expected
        print(path, path.stat().st_size, len(rows), "warm median wall us/move",
              round(median(elapsed), 2), "CPU s including open/close and child",
              round(cpu() - start, 4))
