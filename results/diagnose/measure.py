"""The proposed measure: the share of 6,705 published open positions where a player keeps the value.
python3 results/diagnose/measure.py target/release/examples/zero PLAYER.mind..."""
import hashlib, json, subprocess, sys
raw = open("work/crossover/pons.json", "rb").read()
assert hashlib.sha256(raw).hexdigest() == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
rows = json.loads(raw)["positions"]
sign = lambda x: (x > 0) - (x < 0)
legal = [[sign(x) for x in r["scores"] if x != -1000] for r in rows]
assert all(len(set(l)) > 1 for l in legal)
print(f"a random move: {100 * sum(l.count(max(l)) / len(l) for l in legal) / len(rows):.2f}%")
for player in sys.argv[2:]:
    out = subprocess.run([sys.argv[1], "play", "connect-four", player], input="".join(f"0 {r['moves']}\n" for r in rows),
                         capture_output=True, text=True, check=True).stdout.split("\n")
    kept = [sign(r["scores"][int(o.split()[0])]) == max(l) for r, o, l in zip(rows, out, legal)]
    p = sum(kept) / len(kept)
    part = [[k for k, r in zip(kept, rows) if lo <= r["depth"] < hi] for lo, hi in ((0, 9), (9, 17), (17, 25), (25, 42))]
    print(f"{player}: {100 * p:.2f}% +- {196 * (p * (1 - p) / len(kept)) ** .5:.2f}; with 2-8, 9-16, 17-24, 25-36 stones: " + ", ".join(f"{100 * sum(x) / len(x):.1f}%" for x in part))
