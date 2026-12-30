"""Recorded component CPU and logical games. Duplicate players are counted explicitly."""

from inputs import out, read, put


def total(path):
    return sum(read(out / path))


def compute():
    runs = read(out / "cpu.gz")
    assessment = read(out / "exam.json")
    steps = [v for r in runs for v in r["steps"]]
    studies = [read(out / f"study-{h}.gz") for h in range(12)]
    proposals = [
        v for s in studies for r in s["rounds"] for v in r["proposals"].values()
    ] + [s["forks"][k] for s in studies for k in ("intact", "reuse")]
    root = out / "replication"
    paired = read(root / "cpu.json")
    secondary = read(root / "exam.json")
    return dict(
        input=sum(r["inputs"] for r in runs),
        fit=sum(r["fit"] for r in steps),
        private=sum(r["play"] for r in steps),
        single_process_peak=max(v[2] for s in steps for v in s["native"]),
        checked=sum(p["scores"] for p in proposals),
        native=len(proposals),
        rank=sum(r["rank"] for r in assessment),
        exam=sum(r["direct"] + r["solver"][0] + r["uct"][0] for r in assessment),
        splice=total("splice/cpu.json"),
        timing=total("timing/cpu.json"),
        second=sum(r["play"] + r["solver"][0] for r in read(out / "followup/cpu.json")),
        replication=sum(r["train"] + r["collection"] for r in paired),
        replication_exam=sum(r["direct"] + r["solver"][0] for r in secondary),
    )


if __name__ == "__main__":
    result = compute()
    put(out / "costs.json", result)
    print(result)
