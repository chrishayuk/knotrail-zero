"""Compare independent depth-first proof with the batch breadth-first verifier."""

from collections import defaultdict
from represent2_depth import root
from represent2_mine import exe
from represent2_scores import table
from privileged_data import save
import subprocess
import runpy


def verify():
    from represent2_exam import config

    cfg = config()
    ref = runpy.run_path("scripts/cup-audit.py")
    sets = defaultdict(dict)
    for line in (root / "proofs.txt").read_text().splitlines():
        name, s, flag, n, _ = line.split()
        sets[name][s] = flag
    rows = []
    archive = []
    for identity in [
        "primary",
        "matched-0",
        "self-307051",
        "self-307052",
        "spread",
        "raw",
        "rule",
        "mixed",
        "step-8",
        "step-32",
        "step-128",
        "step-512",
    ]:
        name = cfg["alias"][identity]
        spec = cfg["spec"][name]
        cases = sets[name]
        data = subprocess.check_output(
            [exe, "verify", *spec], text=True, input="\n".join(cases) + "\n"
        )
        visits = 0
        for expected, line in zip(cases, data.splitlines(), strict=True):
            s, flag, count, path = line.split()
            assert s == expected and cases[s] == flag, (name, expected, flag)
            if flag == "F":
                proof = s + "".join(str(int(c) - 1) for c in path)
                win = ref["winner"](proof)
                assert win is None or win != len(s) % 2
            visits += int(count)
            archive.append(f"{identity} {line}\n")
        rows.append(
            [identity, len(cases), sum(f == "W" for f in cases.values()), visits]
        )
        print(rows[-1], flush=True)
    table("verification", "name roots wins calls", rows)
    save(root / "verification.txt", "".join(archive))


if __name__ == "__main__":
    verify()
