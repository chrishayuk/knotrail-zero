"""Check earlier commitments. Lock every evaluation entrant before examination."""

import json
from pathlib import Path
from represent_models import check
from represent2_depth import lab, root
from represent2_scores import table
from represent2_nominate import read_plan, ranked
from represent2_self import seeds
from privileged_data import save, digest

original = [
    "frozen-direct",
    "visits-576-pool",
    "exact-576-pool",
    "refit-local",
    "refit-whole",
]
neural = "net-307011"


def file(base, ext=""):
    return str(lab / (base + ".diag" + ext))


def line(base, ext="", mode="share", gate=""):
    return [file(base, ext), mode] + ([str(lab / (gate + ".rules"))] if gate else [])


def prepare():
    info = read_plan()
    name, ext, mode, gate, n, _ = ranked()[0]
    assert (name, ext, mode, gate, n) == tuple(
        info[k] for k in ("name", "extension", "mode", "gate", "correct")
    )
    roster = {"primary": line(name, ext, mode, gate)}
    roster.update(
        {
            "ungated": line(name, ext, mode),
            "runner": line("large-tree", "", "share", "gate-mixed-0"),
            "runner-plain": line("large-tree"),
            "little-tree": line("fast-tree"),
            "equal-slots": line("half-five"),
            "noisy": line("noise"),
        }
    )
    for i in range(3):
        if i:
            roster[f"repeat-{i}"] = line(f"repeat-{i}", ext, mode, gate)
        roster[f"matched-{i}"] = line(f"matched-{i}", ext, mode)
    for seed in seeds:
        roster[f"self-{seed}"] = line(f"autonomous/{seed}-acquired", ext, mode)
        if gate:
            roster[f"self-{seed}"].append(str(lab / f"autonomous/{seed}-rule.rules"))
        roster[f"own-match-{seed}"] = line(f"autonomous/{seed}-matched", ext, mode)
        roster[f"own-raw-{seed}"] = line(f"autonomous/{seed}-local")
    roster.update(
        {
            "raw": line("raw"),
            "spread": line("spread"),
            "tree": line("tree-mixed"),
            "wide6": line("six-256", ".initial"),
            "rule": line("mixed", ".initial", "share", "gate-mixed-0"),
            "mixed": line("mixed", ".initial"),
            "permuted": line("permuted-1024"),
            "shuffle": line("shuffled"),
            "paired": line("duel-center"),
            "thin": line("triple-256"),
            "small": line("list-center"),
            "unshared": line("spread", "", "single"),
            **{f"step-{n}": line(f"spread-{n}") for n in [8, 32, 128, 512]},
            **{f"step-raw-{n}": line(f"raw-{n}") for n in [8, 32, 128, 512]},
            **{f"history-raw-{n}": line(f"raw-{n}") for n in [301001, 301002, 301003]},
            **{f"history-{n}": line(f"spread-{n}") for n in [301001, 301002, 301003]},
        }
    )
    # Exact duplicates of a contestant are evaluated once and explicitly aliased.
    names = {}
    alias = {}
    for k, v in roster.items():
        sig = tuple(digest(Path(a)) if j != 1 else a for j, a in enumerate(v))
        alias[k] = names.setdefault(sig, k)
    unique = {k: v for k, v in roster.items() if alias[k] == k}
    matches = (
        original
        + [neural, "net-reflection"]
        + [k for k in unique if not k.startswith(("step-", "history-", "permuted"))]
    )
    evaluations = original + [neural, "net-reflection"] + list(unique)
    design = dict(spec=unique, alias=alias, matches=matches, panels=evaluations)
    save(root / "roster.json", json.dumps(design, indent=2) + "\n")
    files = {Path(t) for args in unique.values() for j, t in enumerate(args) if j != 1}
    files.update(
        [
            lab / f"{neural}.npz",
            lab / "examples.txt",
            Path("work/crossover/arena.pt"),
            Path("work/crossover/pons.json"),
            Path("work/crossover/7x6.book"),
            Path("work/crossover/pons"),
            Path("results/championship/direct.model"),
            Path("results/championship/guided.model"),
        ]
    )
    files.update(Path("work/privileged") / (k + ".diagnostic") for k in original[1:3])
    files.update(
        Path("work/represent") / f"{t}{e}"
        for t in ("whole", "local")
        for e in (".refit", "-1024.tables")
    )
    files.update(Path("examples/relations").glob("*.rs"))
    files.update(
        root / k
        for k in [
            "protocol.md",
            "extensions.md",
            "examination.md",
            "openings.txt",
            "examination.sha256",
            "ranking.csv",
            "design.json",
            "roster.json",
            "transfer.sha256",
            "blocks.sha256",
            "additional.md",
            "selfplay.sha256",
        ]
    )
    for prior in ("examples", "players", "local", "freeze"):
        check(Path(f"results/represent/{prior}.sha256"))
    for name in ("examination", "selfplay", "transfer", "blocks"):
        check(root / (name + ".sha256"))
    save(root / "players.sha256", "".join(f"{digest(p)}  {p}\n" for p in sorted(files)))
    print("frozen", len(matches), len(evaluations), len(files))
    logs = [r.split() for r in (lab / "control.log").read_text().splitlines()]
    assert len(logs) == 24 and all(
        int(k) == i and int(s) == 307011 for i, (s, k, _, _) in enumerate(logs, 1)
    )
    table("control", "seed epoch mean_loss cpu_cumulative_s", logs)


if __name__ == "__main__":
    prepare()
