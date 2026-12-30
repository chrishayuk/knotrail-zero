"""Offline replay of the first matched fork and the full qualification curves."""

from pathlib import Path
import json
from curriculum import out, read, options, apply, start, state, methods

p = Path(__file__).resolve().parent
forks = []
for h in range(12):
    branches = []
    for method in ("self", "random"):
        r = read(out / f"{method}-{h}.gz")[0]
        b = start()
        opening = bytes.fromhex(r["paths"][0])
        for t, m in enumerate(opening):
            apply(b, "BW"[t % 2], m)
        c = "B"
        frames = []
        for m, x, y, *v in r["records"][0]:
            if not options(b, c):
                c = "W" if c == "B" else "B"
            assert state(b, c) == (x, y)
            frames.append(["".join(b), c, m, v])
            apply(b, c, m)
            c = "W" if c == "B" else "B"
        frames.append(["".join(b), c, None, []])
        branches.append(frames)
    assert (
        branches[0][0][:2] == branches[1][0][:2]
        and branches[0][0][3] == branches[1][0][3]
    )
    forks.append(branches)
s = read(out / "summary.json")
curves = {m: [s["initial"], *s["table"][m]["curve"]] for m in methods}
data = json.dumps(dict(forks=forks, curves=curves), separators=(",", ":"))
text = (p / "experience.template").read_text().replace("EVIDENCE", data)
(p / "Experience.html").write_text(text)
