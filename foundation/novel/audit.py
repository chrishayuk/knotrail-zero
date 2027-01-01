"""Standard library + Rust. No dependency on learners, native players or teaching code."""

from pathlib import Path
import json, gzip, subprocess, tempfile

out = Path(__file__).resolve().parent / "results"


def read(name):
    p = out / name
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def panel(name, j):
    n = {
        "old": 8,
        "starts": 4,
        "new-starts": 16,
        "ends": 8,
        "new-ends": 8,
        "new-uct": 4,
    }[name]
    return [x for k in range(n) for x in read(f"{name}{j}-{k}.gz")]


def lines():
    paths = set()

    def record(p):
        assert p not in paths
        paths.add(p)
        return "R " + p

    for h in range(12):
        for j, roots in enumerate(read(f"roots{h}.gz")):
            tapes = read(f"tapes{h}-{j}.gz")
            for i, p in enumerate(roots):
                yield record(p)
                for group in tapes.values():
                    if group is None:
                        continue
                    for offers in group[i]:
                        assert len(offers) == 4
                        for path, d in offers:
                            yield f"L {path} {d}"
    for name in [
        "parents",
        "old",
        "ends",
        "new-ends",
        "starts",
        "new-starts",
        "new-uct",
    ]:
        for j in range(3 if name == "old" else 2):
            for row in read(f"parents{j}.gz") if name == "parents" else panel(name, j):
                if isinstance(row, list):
                    assert len(row) == 2 and row[0]["path"] == row[1]["path"]
                    yield record(row[0]["path"])
                    for seat, x in enumerate(row):
                        for path, y in [*x["refs"].values(), *x["players"]]:
                            yield f"G {path} {y*(-1)**seat}"
                else:
                    yield record(row["path"])
                    for path, y in [*row["refs"].values(), *row["players"]]:
                        yield f"T {path} {y}"
                    assert len(row["ceil"]) == 3
                    yield "C " + "".join(map(str, row["ceil"])) + " " + " ".join(
                        k + bytes(v).hex() for k, v in row["offers"].items()
                    )
                    assert (
                        not any(
                            x[1] for x in row["players"] + list(row["refs"].values())
                        )
                        or row["ceil"][0]
                    )
                    assert (
                        not any(
                            row["refs"][k][1]
                            for k in ("A", "B", "hold", "reset", "retain")
                        )
                        or row["ceil"][1]
                    )
                    assert row["ceil"][1] <= row["ceil"][2] <= row["ceil"][0]


if __name__ == "__main__":
    from collections import Counter

    counts = Counter()
    with tempfile.TemporaryDirectory() as d:
        exe = Path(d) / "verify"
        subprocess.run(
            ["rustc", "--edition=2021", "-O", out.parent / "independent.rs", "-o", exe],
            check=True,
        )
        with subprocess.Popen([exe], stdin=subprocess.PIPE, text=True) as proc:
            for line in lines():
                print(line, file=proc.stdin)
                counts[line[0]] += 1
        assert proc.returncode == 0
    print(counts)
