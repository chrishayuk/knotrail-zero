"""Account separately for old discovery, teaching, private qualification and testing."""

from measure import load
from data import out, freeze
from statistics import mean
import gzip
import io
import csv
import math


def emit(p, rows):
    raw = io.StringIO()
    writer = csv.DictWriter(raw, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    freeze(p, raw.getvalue())


def cpu(m, n=10):
    return sum(x[0] for x in m["init"] + m["cycle"][:n]) + m["assembly"]


def ledger(fresh):
    root = out / "confirm" if fresh else out
    d = load(("confirm/" if fresh else "") + "costs.json.gz")
    n = 36 if fresh else 12
    rows = []
    for k in range(n):
        src = d[f"past-{k}.gz"]
        tgt = d[f"later-{k}.gz"]
        source = d[f"h{k}-prior.gz" if fresh else f"run-{k}-source-36.json.gz"]

        def runs(m):
            return d[f"h{k}-{m}.gz" if fresh else f"run-{k}-{m}-32.json.gz"]

        ids = [
            int(s.split()[0])
            for s in gzip.decompress((root / f"later-{k}.gz").read_bytes()).splitlines()
        ]
        assert len(ids) == tgt["positions"]
        sims = [
            sum(a <= i < b for i in ids) * tgt["budget"]
            for a, b in [(0, 32), (32, 48), (48, 64)]
        ]
        donor = src["cpu"] + cpu(source)
        saved = cpu(runs("S"), 2) - cpu(runs("P"), 2)
        rows.append(
            dict(
                k=k,
                sims=tgt["budget"],
                donor_simulations=src["positions"] * 128,
                teaching_simulations=sims[0],
                private_simulations=sims[1],
                sealed_simulations=sims[2],
                teacher_panel_cpu=tgt["cpu"],
                donor_examples=source["examples"],
                donor_private=source["private"],
                donor_teacher_cpu=src["cpu"],
                donor_fit_cpu=round(cpu(source), 6),
                donor_cost=round(donor, 6),
                donor_slots=6 * 1056,
                P_directory_bytes=runs("P")["directory" if fresh else "priorities"],
                teaching=runs("P")["examples"],
                private=runs("P")["private"],
                A2=round(cpu(runs("A"), 2), 6),
                P2=round(cpu(runs("P"), 2), 6),
                S1=round(cpu(runs("S"), 1), 6),
                S2=round(cpu(runs("S"), 2), 6),
                P2_with_donor=round(cpu(runs("P"), 2) + donor, 6),
                T2_including_tiny=round(cpu(runs("tiny")) + cpu(runs("T")), 6)
                if fresh
                else "",
                A10=round(cpu(runs("A")), 6),
                P10=round(cpu(runs("P")), 6),
                P2_disk=runs("P")["cycle"][1][3],
                P10_disk=runs("P")["cycle"][-1][3],
                P10_compressed=runs("P")["final_gz"],
                P2_peak=max(t[1] for t in runs("P")["cycle"][:2]),
                saved_vs_S2=round(saved, 6),
            )
        )
    emit(root / "ledger.csv", rows)
    avg = {k: mean(r[k] for r in rows) for k in rows[0] if rows[0][k] != ""}
    print(
        "fresh" if fresh else "initial",
        {k: round(v, 4) for k, v in avg.items() if k not in ["k", "sims"]},
    )
    print(
        "amortisation at equal two-cycle count",
        math.ceil(avg["donor_cost"] / avg["saved_vs_S2"]),
    )
    print(
        "teacher CPU total",
        sum(t["cpu"] for t in d.values() if "seed" in t),
        "native jobs + assembly CPU total",
        sum(cpu(t) for t in d.values() if "init" in t),
        "native maximum peak",
        max(r[1] for t in d.values() if "init" in t for r in t["cycle"] + t["init"]),
    )
    if fresh:
        for m in ["T", "P", "Q", "K", "Minus", "Freq"]:
            print(m, mean(d[f"h{k}-{m}.gz"]["distinct"] for k in range(n)))
        print(
            "column offers including repeats",
            sum(
                len(t["cycle"])
                * (
                    1056
                    if any(a in f for a in ("prior", "placebo", "tiny", "-S."))
                    else 64
                )
                for f, t in d.items()
                if "cycle" in t
            ),
        )
    return rows


if __name__ == "__main__":
    ledger(False)
    ledger(True)
