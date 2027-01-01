"""Find live counterexamples to additive scoring. Recover all eight legal histories."""

from shared_v import study, res, work, store
import gzip
import json
import subprocess
import shutil


def terms(k):
    name = "plateau" if k < 3 else "induced"
    data = json.loads((res / f"{name}-{k % 3}.json").read_text())
    old = {t[0] for t in data["stalled"]}
    return [r + [int(bool(r[4]) and r[4] not in old)] for r in data["library"]]


def search():
    root = work / "cubes"
    root.mkdir(exist_ok=True)
    for path in (study / "cubes.rs", study / "observer.rs", work / "player/game.rs"):
        shutil.copyfile(path, root / path.name)
    (root / "kernel.rs").write_text(
        (res / "packed.rs").read_text().split("fn inspect(")[0]
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "cubes.rs",
            "-o",
            "search",
        ],
        cwd=root,
        check=True,
    )
    text = "".join(
        " ".join(str(v) for r in terms(k) for v in r) + "\n" for k in range(6)
    )
    (root / "terms.txt").write_text(text)
    paths = [
        bytes.fromhex(row.split()[0])
        for row in gzip.open(res / "replica-proofs.gz", "rt")
    ]
    data = "".join(" ".join(map(str, p)) + "\n" for p in paths[:2048])
    out = subprocess.check_output(
        [root / "search", root / "terms.txt"], text=True, input=data
    )
    print(out, flush=True)
    result = []
    for line in out.splitlines():
        k, j, t, a, b, id, total, later, *moves = map(int, line.split())
        result.append(
            dict(
                fit=k,
                source=j,
                path=list(paths[j][:t]),
                options=moves,
                pair=[a, b],
                term=id,
                margin=total,
                later=later,
            )
        )
    store("cubes.json", json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    search()
