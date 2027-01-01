"""Replay all paid labels, games and proof streams outside fitting and aggregation."""

from report import *
import subprocess

tmp = Path("work/depth")


def compile_rust(src, target):
    subprocess.run(
        ["rustc", "--edition=2021", "-O", src, "-o", tmp / target], check=True
    )


def inspect(kind):
    game = "o" if kind == "t" else kind
    counts = {"roots": 0, "teaching": 0, "games": 0, "trees": 0}
    checks = []
    results = []
    c_trees = []
    answers = []

    def root(p):
        counts["roots"] += 1
        if game == "o" and p:
            checks.append("R " + p)

    def terminal(p, x, score, mode):
        counts["teaching" if mode == "L" else "games"] += 1
        if game == "o":
            if not p:
                checks.append("R " + x[:2])
                score = -score
                x = x[2:]
            checks.append(f"{mode} {x} {score}")
        else:
            checks.append(p + x)
            results.append(score * (-1) ** (len(x) // 2))

    def proof(p, x, y):
        counts["trees"] += 1
        if game == "o":
            checks.append(f"T {x} {y}")
        else:
            c_trees.append(p + " " + x)
            answers.append(y)

    def flush():
        if game == "o":
            subprocess.run(
                [tmp / "scan"],
                input="\n".join(checks) + "\n",
                text=True,
                stdout=subprocess.DEVNULL,
                check=True,
            )
        else:
            for path, rows, ys in [
                ("c-replay", checks, results),
                ("c-proof", c_trees, answers),
            ]:
                if rows:
                    r = subprocess.check_output(
                        [tmp / path], input="\n".join(rows) + "\n", text=True
                    )
                    assert list(map(int, r.split())) == ys
        for a in (checks, results, c_trees, answers):
            a.clear()

    for h in range(6):
        for i, ps in enumerate(
            load(out / f"{kind}{h}-roots.gz"), 3 if kind == "t" else 0
        ):
            if not ps:
                continue
            for receipt in load(out / f"{kind}{h}-l{i}.gz").values():
                lines = receipt["lines"]
                assert len(lines) == (
                    352 if kind == "t" and len(lines) == 352 else len(ps)
                )
                for p, actions in zip(ps, lines):
                    root(p)
                    for ts in actions:
                        assert len(ts) == 2
                        for x, t in ts:
                            terminal(p, x, t, "L")
            flush()
    if kind == "t":
        for k in ["challenge", "eight"]:
            for j in range(0, 256, 32):
                for r in load(out / f"t-{k}-{j}.gz"):
                    p = r["root"]
                    root(p)
                    for row in r["data"]:
                        for v in row.values():
                            if k == "eight":
                                proof(p, *v)
                            else:
                                for seat, (x, t) in enumerate(v):
                                    terminal(p, x, t * (-1) ** seat, "G")
                flush()
    else:
        for k in [*load(out / f"{game}-exam.json"), "repeat"]:
            for rows in blocks(game, k):
                for row in rows:
                    p = row["root"]
                    root(p)
                    if k in ["six", "eight"]:
                        for x, t in row["data"]:
                            proof(p, x, t)
                    else:
                        for seat, policies in enumerate(row["data"]):
                            for x, t in policies:
                                terminal(p, x, t * (-1) ** seat, "G")
                flush()
    print(kind, counts, flush=True)
    return counts


if __name__ == "__main__":
    compile_rust("foundation/novel/independent.rs", "scan")
    compile_rust("foundation/two/verify.rs", "c-proof")
    compile_rust("foundation/invent/replay.rs", "c-replay")
    for k in sys.argv[1:]:
        receipt = out / f"{k}-check.json"
        counts = inspect(k)
        if receipt.exists():
            assert counts == load(receipt)
        else:
            receipt.write_text(json.dumps(counts) + "\n")
