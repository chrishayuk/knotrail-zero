"""Create a self-contained viewer. Examples sampled by recorded decision and consequence."""

from judge_data import g, out, rows, np, scores
from foundation.judgement.verify import independent
from world import replay
import json
from pathlib import Path


def examples(panel, h):
    model = g.load(out / f"fit{h}.gz")
    examples = {}
    for start in range(0, len(panel), 16):
        block = list(rows(panel[start : start + 16]))
        values = scores(model, np.array([z[4] for z in block]))["cross/rank"]
        for i in range(12):
            offers = [(values[j], z) for j, z in enumerate(block) if z[2] == i]
            offers.sort(key=lambda t: -t[0])
            k = (len(offers) + 2) // 4
            for rank, (v, (r, root, _, seat, _, s)) in enumerate(offers, 1):
                j = independent(s, h)
                a, b = s[0][1], s[j][1]
                if a == b or (
                    k and offers[k - 1][0] == offers[k][0] and v == offers[k - 1][0]
                ):
                    continue
                key = ("Granted" if rank <= k else "Withheld") + (
                    " · helpful" if a < b else " · harmful"
                )
                ply = s[0][2]
                if key in examples:
                    continue
                prefix = bytes.fromhex(s[0][0][: 2 * ply])
                examples[key] = dict(
                    root=root,
                    h=h,
                    source=i,
                    seat=seat,
                    rank=rank,
                    k=k,
                    n=len(offers),
                    board=replay("o", prefix),
                    actions=s[0][7:],
                    results=[a, s[1][1], b],
                    uses=j,
                    index=start + r,
                    ply=ply,
                )
        if len(examples) == 4:
            return examples
    raise ValueError


if __name__ == "__main__":
    folder = Path(__file__).parent
    cases = examples(g.load(out / "test0.gz"), 6)
    g.write(out / "examples.json", cases)
    numbers = {}
    for key in ("report", "replica", "new_histories", "new_openings"):
        numbers[key] = {}
        for protocol, report in g.load(out / (key + ".json")).items():
            numbers[key][protocol] = {
                method: [
                    r["score"]["batch"][0],
                    r["k"],
                    r["better"],
                    r["worse"],
                    r["neutral"],
                    r["retention"],
                ]
                for method, r in report.items()
            }
    (folder / "Judgement.html").write_text(
        (folder / "viewer.template")
        .read_text()
        .replace(
            "ARCHIVE_HERE",
            json.dumps(
                [cases, numbers, g.load(out / "witness.gz")], separators=(",", ":")
            ),
        )
    )
