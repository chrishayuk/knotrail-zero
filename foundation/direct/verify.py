"""No third-party data or live players. Independent Rust rules and byte checks."""

from results4 import *
import hashlib, subprocess, tempfile


def sha(x):
    return hashlib.sha256(x).hexdigest()


def key(s):
    columns = [""] * 7
    for j, c in enumerate(map(int, s)):
        columns[c] += "XO"[j % 2]

    def bits(cols):
        return sum(
            (1 if v == "O" else 2) << (i * 7 + j)
            for i, col in enumerate(cols)
            for j, v in enumerate(col)
        )

    v = (min(bits(columns), bits(columns[::-1])) * 0x9E3779B97F4A7C15) % 2**64
    return str(v ^ (v >> 31))


def packed(s):
    return bytes(map(int, s)).hex()


def verify():
    panel = get("dev")
    seen = set()

    def unique(ps):
        for s in ps:
            k = key(s)
            assert len(s) == 6 and int(k) % 2 == 1 and k not in seen
            seen.add(k)

    unique(panel)
    lines = []

    def check(roots, pairs):
        for s, pair in zip(roots, pairs, strict=True):
            lines.append("R " + packed(s))
            assert len(pair) == 2
            for seat, (path, result) in enumerate(pair):
                lines.append(f"G {packed(path)} {result*(-1)**seat}")

    for j in range(6):
        fit = get(f"fit{j}")
        a = fit["records"]
        assert fit["pin"] != fit["withdrawn"]
        assert (
            a[0]["promote"]
            and not a[0]["execute"]
            and all(row["execute"] and not row["promote"] for row in a[1:])
        )
        assert set(a[0]["origins"]).isdisjoint(seen)
        assert set(a[-1]["checks"]) == seen
        for name, z in a[0]["definition"]["source"].items():
            assert sha((r.parent / name).read_bytes()) == z
        cfg = a[-1]["definition"]
        assert cfg["threshold"] == 5000 and cfg["guard"] == 1
        f = "".join(row["definition"]["program"] for row in a[1:-1])
        assert sha(f.encode()) == cfg["references"][j]
        assert all(v["promoted"] == [0] for v in a[1:-1])
        assert a[-1]["parents"] == list(range(1, len(a) - 1))
        for g in get(f"practice{j}").values():
            check(panel, g)
    for n in ["hold", "native"]:
        d = get(n)
        unique(d["roots"])
        for games in d["games"]:
            check(d["roots"], games)
    for root, bank in get("proof"):
        lines.append("R " + root)
        for trace, y in bank:
            assert y in (0, 1)
            lines.append(f"T {trace} {y}")
    if (r / "scale.gz").exists():
        scale = get("scale")
        unique(scale["roots"])
        for j, v in enumerate(scale["logs"]):
            check(panel if j == 0 else scale["roots"], v)
        score = [points(g) for g in scale["logs"]]
        assert ci(a - b for a, b in zip(score[2], score[1])) == scale["diff"]
        print("scale", list(map(ci, score)), scale["diff"])
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "replay"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", r.parents[1] / "rc2/cscan.rs", "-o", exe],
            check=True,
        )
        counts = json.loads(
            subprocess.check_output([exe], input="\n".join(lines) + "\n", text=True)
        )
    print("roots, games, proofs", counts)
    assert counts[2] == 672
    assert summary() == json.loads((r / "summary.json").read_text())


if __name__ == "__main__":
    verify()
