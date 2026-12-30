"""Persistent four-block trials. No assessment imports or new teacher calls."""

import sys
import tempfile
import struct
import shutil
from pathlib import Path

sys.path.insert(0, "search-study/vi")
from data import put, read, section, sha
from run import tool, parse
from follow import payload, path, cpu

root = Path("search-study/vii/transfer")
dest = root / "results"
lab = Path("work/vii/transfer")
dest.mkdir(exist_ok=True)
lab.mkdir(exist_ok=True, parents=True)

schedules = dict(none="0000", full="3333", taper="3210", abrupt="3300")


def priorities(entries):
    assert 0 < len(entries) <= 32
    assert len(set((a, b) for a, b, g in entries)) == len(entries)
    return section(bytes(v for x in entries for v in x[:2])) + section(
        bytes(1 + g for a, b, g in entries)
    )


def initialise(data, entries, old):
    assert data[-12:] == bytes(12)
    return (
        data[:-12]
        + priorities(entries)
        + section(
            b"".join(struct.pack("<iiii", a, b, g, w) for _, a, b, g, _, w in old)
        )
    )


def run(data, edit, filename, check=None):
    with tempfile.TemporaryDirectory(dir=lab) as name:
        f = Path(name)
        shutil.copy2(lab / "learn", f / "learn")
        costs = []

        def call(cmd, *args):
            text, work = tool(f, cmd, "state", *args)
            costs.append([cmd, *work, (f / "state").stat().st_size])
            return text

        packet = f / "lesson"
        packet.write_bytes(data)
        call("vi-init", "P", "lesson")
        packet.unlink()
        initial = parse(call("vi-show"))[0]
        history = [initial]
        before = []
        for block in range(4):
            change = edit(block, history)
            if change:
                packet.write_bytes(change)
                state = parse(call("vi-edit", "lesson"))[0]
                packet.unlink()
            else:
                state = history[-1]
            assert state["tick"] == block
            before.append([state[k] for k in ["pin", "digest", "loss"]])
            assert set(z.name for z in f.iterdir()) == {"state", "learn"}
            row = parse(call("vi-step", 1))[0]
            assert (
                row["tick"] == block + 1
                and row["n"] == 64
                and row["loss"] <= state["loss"]
            )
            assert row["terms"][: len(state["terms"])] == state["terms"]
            history.append(row)
            if check:
                check(block, row)
        assert parse(call("vi-show"))[0]["digest"] == history[-1]["digest"]
        put(dest / filename, dict(start=sha(data), before=before, hist=history))
        return costs


def support(h):
    start = cpu()
    raw = payload(h, "A")[0]
    old = read(path(h, "C"))[0]["terms"]
    menu = list(dict.fromkeys((a, b, -1) for _, a, b, *_ in old))[:32]
    data = initialise(raw, menu, old)
    meta = dict(assembly=cpu() - start)
    for m, seq in schedules.items():

        def update(j, history):
            weights = b"".join(
                struct.pack("<i", int(t[-1] * int(seq[j]) / 3)) for t in old
            )
            return bytes(8) + section(weights)

        def check(j, row):
            if m == "none" or j < 2 and m in ("full", "abrupt") or j == 0:
                ref = read(path(h, "P" if m == "none" else "C"))[j + 1]
                assert all(
                    row[key] == ref[key]
                    for key in ("digest", "offer", "selected", "loss")
                )
            assert [t[-1] for t in row["terms"][: len(old)]] == [
                int(t[-1] * int(seq[j]) / 3) for t in old
            ]

        meta[m] = run(data, update, f"w-{h}-{m}.gz", check)
    return meta


def collect(stem, n, fn):
    costs = []
    for h in range(n):
        f = lab / f"{stem}-{h}.json"
        if not f.exists():
            put(f, fn(h))
        costs.append(read(f))
        print(stem, h, flush=True)
    files = sorted(dest.glob(stem + "-*-*.gz"))
    assert len(files) == n * (4 if stem == "w" else 10)
    put(dest / f"{stem}-lock.json", {f.name: sha(f.read_bytes()) for f in files})
    if not (dest / f"{stem}-cpu.gz").exists():
        put(dest / f"{stem}-cpu.gz", costs)


if __name__ == "__main__":
    collect("w", 36, support)
