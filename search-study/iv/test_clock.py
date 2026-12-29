"""Offline fault injection into copies of the four smoke transcripts."""

from pathlib import Path
from tempfile import TemporaryDirectory
from audit_clock import audit, validate


def rejects(fn, *args):
    try:
        fn(*args)
    except AssertionError:
        return
    raise AssertionError("accepted corrupted transcript")


folder = Path("search-study/iv/results/rehearsal")
starts = Path("results/championship2/openings.txt")
prefix = starts.read_text().splitlines()[0]
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name in ["inputs.txt", "25-0.pair", "25-1.pair"]:
        (root / name).write_bytes((folder / name).read_bytes())
    audit(root, starts, True, True)
    last = root / "25-1.pair"
    last.rename(root / "tail.new")
    audit(root, starts, True)
    rejects(audit, root, starts, True, True)
    first = root / "25-0.pair"
    first.rename(last)
    rejects(audit, root, starts, True)
    raw = last.read_bytes()
    rejects(validate, raw.splitlines()[0], 25, 0, prefix)
    for index, value in [
        (0, "100"),
        (1, "1"),
        (2, prefix + "0000000"),
        (3, "3"),
        (4, "0/25000"),
        (4, "200/0.5"),
    ]:
        lines = raw.decode().splitlines()
        cols = lines[0].split()
        cols[index] = value
        rejects(validate, (" ".join(cols) + "\n" + lines[1]).encode(), 25, 0, prefix)
print("smoke replay, partial restart, gap and corruption checks passed")
