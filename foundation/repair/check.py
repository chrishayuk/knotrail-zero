"""Check, then archive compact, replayable receipts without scratch build products."""

from common import out, archive, here, load, write, digest
from repair_exam import sealed, proof, earliest
from competition import arms
from guided import roles
from collect import rows
from fit import evidence
from world import replay
from pathlib import Path
import subprocess
import os


def board36():
    p = load(archive / "o0.gz")
    root = tuple(p["roots"]["ends"][36])
    b = replay("o", root)
    for role, k in [("A", "base"), ("B", "alternative")]:
        flag, seq, _ = proof(b, root, role)
        assert [flag, seq] == p["proofs"][p["proof_map"][k]][36]
    assert earliest(b, root) == ((6, 1), (61, 47))
    print(
        "Board 36 live A/B streams matched and first consequential fork G1 B1 F8/H6 verified"
    )


def origin():
    records = load(out / "origins.json")
    path = Path(os.environ.get("PONS_DIR", "../crossover"))
    prefixes = [r["path"][: r["drops"][-1]["ply"] - 1] for r in records.values()]
    query = "\n".join(prefixes) + "\n"
    raw = subprocess.check_output(
        ["./pons", "-w", "-a"], input=query, text=True, cwd=path
    )
    for (key, r), p, row in zip(
        records.items(), prefixes, raw.splitlines(), strict=True
    ):
        assert row.startswith(p + " ")
        score = list(map(int, row[len(p) :].split()))
        moves = [None if v == -1000 else (v > 0) - (v < 0) for v in score]
        d = r["drops"][-1]
        assert len(moves) == 7 and max(x for x in moves if x is not None) == 1
        assert moves[d["observed"] - 1] == r["values"][d["ply"]] < 1
        assert [moves[c - 1] for c in d["choices"]] == d["after"]
        r["last_scores"] = moves
    write(here / "origins.json", records)


if __name__ == "__main__":
    here.mkdir(exist_ok=True)
    board36()
    origin()
    models = sealed()
    fits = {}
    for key in models:
        h, m = key.split("-")
        fit = load(out / f"{key}.json")
        assert fit["source"] == digest(evidence(int(h), m))
        fits[key] = fit
    write(here / "fits.gz", fits)
    write(here / "lessons.gz", [rows(h) for h in range(6)])
    for name in ("sources", "all-sealed", "guided-source", "guided-pin"):
        write(here / (name + ".json"), load(out / (name + ".json")))
    for j in range(2):
        p = load(out / f"panel{j}.gz")
        keys = {r["key"] for r in p["models"].values()}
        p["proofs"] = {k: load(out / f"{k}.proof.gz") for k in keys}
        write(here / f"panel{j}.gz", p)
    write(
        here / "guided.gz",
        {
            role: [load(out / f"game-{role}-{i}.gz") for i in range(128)]
            for role in roles
        },
    )
    write(
        here / "direct.gz",
        {
            role: [load(out / f"direct-{role}-{h}.gz") for h in range(6)]
            for role in arms
        },
    )
