"""Recompute every terminal result and reply verdict independently of Python game rules."""

from pathlib import Path
import gzip, json, subprocess, sys

root = Path(__file__).resolve().parent
out = root / "results"


def load(path):
    return json.loads(
        gzip.decompress(path.read_bytes())
        if path.suffix == ".gz"
        else path.read_bytes()
    )


def population(g):
    return [row for i in range(12) for row in load(out / f"{g}-play{i:02}.gz")]


def verify(g):
    terminal = []
    proof = []
    paths = set()

    def add(root):
        assert root not in paths
        paths.add(root)

    def record(root, line, seat):
        suffix, result = line
        terminal.append((root + suffix, result * (-1) ** (len(suffix) // 2 - seat)))

    for group in ["source", "o"] if g == "o" else ["c"]:
        for h in range(6):
            for batch in load(out / f"{group}{h}.gz")["batches"]:
                assert len(batch) == 64
                for r in batch:
                    add(r["path"])
                    assert r["lines"][0][0][:2] != r["lines"][1][0][:2]
                    for line in r["lines"]:
                        record(r["path"], line, 0)
    training = len(terminal)
    info = load(out / f"{g}-index.json")
    n = len(info["policies"])
    rows = population(g)
    assert len(rows) == 384
    for i, r in enumerate(rows):
        add(r["root"])
        for mode in ("once", "repeat"):
            assert len(r[mode]) == n
            for policy in r[mode]:
                if i < 256:
                    assert len(policy) == 2
                    for seat, line in enumerate(policy):
                        record(r["root"], line, seat)
                else:
                    proof.append((r["root"] + " " + policy[0], policy[1]))
    check(g, training, terminal, proof, paths)


def check(g, training, terminal, proof, paths):
    for f, panel in [
        (root / "replay.rs", terminal),
        (Path("foundation/two/verify.rs"), proof),
    ]:
        target = Path("work/invent") / (f.stem + g)
        target.parent.mkdir(exist_ok=True, parents=True)
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                *(["--cfg", "disc"] if g == "o" else []),
                f,
                "-o",
                target,
            ],
            check=True,
        )
        results = subprocess.check_output(
            [target], input="".join(x + "\n" for x, y in panel), text=True
        )
        assert list(map(int, results.splitlines())) == [y for x, y in panel]
    print(
        g,
        training,
        "development lines",
        len(terminal) - training,
        "games",
        len(proof),
        "reply trees",
        len(paths),
        "roots",
        flush=True,
    )


def verify_replication():
    terminal = []
    proof = []
    paths = set()
    for i in range(12):
        for rows in load(out / f"r{i}.gz")["batches"]:
            for r in rows:
                paths.add(r["path"])
                for p, z in r["lines"]:
                    terminal.append((r["path"] + p, z * (-1) ** (len(p) // 2)))
    count = len(terminal)
    for i in range(12):
        for r in load(out / f"rep{i:02}.gz"):
            paths.add(r["root"])
            for record in r["results"]:
                if i < 8:
                    for seat, (p, z) in enumerate(record):
                        terminal.append(
                            (r["root"] + p, z * (-1) ** (len(p) // 2 - seat))
                        )
                else:
                    proof.append((r["root"] + " " + record[0], record[1]))
    assert len(paths) == 3072
    check("c", count, terminal, proof, paths)


if __name__ == "__main__":
    for g in sys.argv[1] if len(sys.argv) > 1 else "oc":
        verify(g)
    if len(sys.argv) == 1:
        verify_replication()
