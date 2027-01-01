"""Replay native scores from persisted repositories in independent processes."""

from forks import dest, prev, read, put, Repo, source, suffix, state, sha, lab
from data import pack
from examine import state as bits
import sys

sys.path.insert(0, "search-study/vii/transfer")
from continuation import verify  # noqa: E402
import tempfile
import struct
import gzip


def restore():
    case = read(prev / "cuts/joint.gz")
    assert case["root"] == 296
    lines = []
    for b, (ms, _) in case["records"].items():
        x, y = bits(b, case["side"])
        lines.append(("0 0 %d %d " % (x, y) + " ".join(f"{m} 1" for m in ms)).encode())
    packet = pack(10, lines)
    hist = source(9)["hist"]
    without = read(prev / "cuts/9-future.gz")["hist"]
    events = []
    with tempfile.TemporaryDirectory(dir=lab) as d:
        r = Repo(d)

        def load(key, target):
            data = gzip.decompress((dest / f"{key}.knotrail.gz").read_bytes())
            assert r.load(data) == state(target)

        def score(key, idx):
            (r.d / "probe").write_bytes(packet)
            r.call("vi-check", "probe", "answer")
            data = (r.d / "answer").read_bytes()
            for f in ("probe", "answer"):
                (r.d / f).unlink()
            n = 0
            for ms, scores in case["records"].values():
                v = list(struct.unpack_from("<" + "i" * len(ms), data, n * 4))
                assert v == scores[idx::5]
                scores[idx::5] = v
                n += len(ms)
            assert len(data) == 4 * n + 8 * len(lines)
            snap = r.sense("vi-show")
            events.append(
                dict(
                    event=key,
                    tip=snap["pin"],
                    scores=n,
                    states=len(lines),
                    digest=sha(data),
                    input=sha(r.file.read_bytes()),
                )
            )

        load("original", hist[-1])
        score("original", 0)
        load("without", without[-1])
        score("refit", 3)
        load("original", hist[-1])
        score("restore", 0)
        load("before", hist[1])
        assert suffix(r, 9, hist[1]) == list(
            zip(source(9)["before"][1:], hist[2:], strict=True)
        )
        score("replay", 0)
        assert events[0]["input"] == events[2]["input"]
        for field in ("tip", "digest"):
            assert (
                events[0][field]
                == events[2][field]
                == events[3][field]
                != events[1][field]
            )
    verify(case)
    print(events[0], flush=True)
    put(dest / "restoration.json", events)


if __name__ == "__main__":
    restore()
