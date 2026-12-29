"""Only own legal positions and finite-horizon outcomes flow to the new learner."""

from discover import root, lab, seeds, games, save, write, run, exclusion, generate
import csv
import json
import hashlib
import sys
from pathlib import Path

baseline = Path("results/represent2/renewal.json")
prior = json.loads(baseline.read_text())["mixed-filter"][:3]
raw, shapes, gate = prior
paths = [root / "protocol.md", root / "starts.txt", baseline, Path(raw), Path(gate)]
models = root / "models.json"


def evidence():
    block = exclusion()
    key = block[0]
    # Hold out the older examination identities. Never pass their labels.
    excluded = {
        key(r.split()[-1])
        for r in Path("work/represent2/fresh.txt").read_text().splitlines()
    }
    learned = set()
    rows = []
    for seed in [*seeds, 308005]:
        if seed == 308005:
            sample = [s for s, _, _ in generate(games[0], seed, 2048, block)]
        else:
            sample = (lab / f"{seed}.games").read_text().splitlines()
        cases = {}
        for g, s in enumerate(sample):
            for i in range(6, len(s) + 1):
                p = s[:i]
                k = key(p)
                if k not in excluded and (seed != 308005 or k not in learned):
                    cases.setdefault(k, (g, p))
        learned.update(cases)
        boards = [s for _, s in cases.values()]
        # In the test split count each board and mirror once.
        lines = run("relations_horizon", [], boards)[2::4]
        masks = []
        for (gi, p), record in zip(cases.values(), lines, strict=True):
            h, s, mask, n = record.split()
            assert h == "3" and s == p
            masks.append(f"{gi} {s} {mask}\n")
        text = "".join(masks)
        save(lab / f"{seed}.train", text)
        rows.append(
            [seed, len(sample), len(masks), hashlib.sha256(text.encode()).hexdigest()]
        )
        print(rows[-1], flush=True)
    write("episodes", "seed games unique evidence_sha256", rows)


def train():
    summary = []
    entrants = {"plain": "plain", "filter": "filter"}
    observed = list(csv.DictReader((root / "geometry.csv").open()))
    for seed in seeds:
        (geometry,) = [
            r["masks"]
            for r in observed
            if int(r["seed"]) == seed
            and int(r["n"]) == 2048
            and r["game"] == "7x6-k4-gravity"
        ]
        # The old prefix is defined on a particular dictionary. Don't reinterpret
        # its field addresses on a new layout.
        assert geometry == shapes
        sample = (lab / f"{seed}.train").read_text().splitlines()
        lines = run("discover_chain", ["fit", raw, geometry, gate], sample)
        for line in lines:
            flavor, rule, covered, eligible, all_examples, compared = line.split()
            summary.append(
                [seed, flavor, rule, covered, eligible, all_examples, compared]
            )
            if seed == seeds[0]:
                entrants[flavor] = rule
        print(seed, lines)
    write(
        "fitted", "seed family rule covered discriminating boards candidates", summary
    )
    save(models, json.dumps({"players": entrants, "prior": prior}, indent=2) + "\n")
    locked = paths + [
        models,
        root / "episodes.csv",
        root / "fitted.csv",
        root / "geometry.csv",
        Path("examples/discover.rs"),
        Path("examples/discover_chain.rs"),
        Path("scripts/discover.py"),
        Path("scripts/discover_train.py"),
    ]
    save(
        root / "players.sha256",
        "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in locked),
    )


if __name__ == "__main__":
    {"evidence": evidence, "fit": train}[sys.argv[1]]()
