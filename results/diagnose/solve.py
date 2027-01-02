"""The value of every move in every position of the records. First the solver is checked."""
import hashlib, json, sys, time
sys.path.insert(0, "results/diagnose")
from board import *

raw = (LAB / "pons.json").read_bytes()
assert hashlib.sha256(raw).hexdigest() == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
assert hashlib.sha256((LAB / "7x6.book").read_bytes()).hexdigest() == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
t, exam = time.time(), json.loads(raw)["positions"]
got = solve([p["moves"] for p in exam])
want = [[None if x == -1000 else x for x in p["scores"]] for p in exam]
assert [[sign(x) for x in r] for r in got] == [[sign(x) for x in r] for r in want]
print(f"the solver agrees with all {len(exam)} published answers, {time.time() - t:.0f} s", flush=True)
ask = {}
for _, _, opening, moves in games():
    for i in range(len(opening), len(moves)):
        k, turned = key(moves[:i])
        ask.setdefault(k, turn(moves[:i]) if turned else moves[:i])
t, keys = time.time(), list(ask)
got = solve([ask[k] for k in keys])
with gzip.open(WORK / "values.gz", "wt") as f:
    for k, r in zip(keys, got):
        f.write(f"{k} {ask[k]} {''.join('X' if x is None else 'LDW'[1 + sign(x)] for x in r)}\n")
print(f"{len(keys)} distinct positions solved, {time.time() - t:.0f} s", flush=True)
