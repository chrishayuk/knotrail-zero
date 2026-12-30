"""Run the next six revision rounds from a checkpoint in an empty working folder."""

import argparse
import subprocess
import tempfile
import json
import gzip
import hashlib
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2]
res = Path(__file__).resolve().parent / "results"


def replay(k):
    with tempfile.TemporaryDirectory() as folder:
        isolated = Path(folder)
        exe = isolated / "learn"
        shutil.copy2(root / "work/consume/learn", exe)
        checkpoint = res / f"checkpoint-{k}.sqlite.gz"
        raw = gzip.decompress(checkpoint.read_bytes())
        db = isolated / "player.sqlite"
        db.write_bytes(raw)

        def call(op, *args):
            return subprocess.check_output(
                [exe, op, db.name, "main", *map(str, args)], cwd=isolated, text=True
            )

        def model():
            return [list(map(int, s.split())) for s in call("use-show").splitlines()]

        before = model()
        log = call("use-step", 3)
        state = db.read_bytes()
        with tempfile.TemporaryDirectory() as second:
            # A new process in a new directory cannot rely on a sidecar.
            other = Path(second)
            shutil.copy2(exe, other / "learn")
            isolated = other
            exe = other / "learn"
            db = other / "state"
            db.write_bytes(state)
            log += call("use-step", 3)
            after = model()
        # Only now inspect the expected outputs.
        fixed = json.loads((res / f"resumed-{k}.json").read_text())
        assert before == fixed["start"] and after == fixed["offline"]
        rows = (res / f"resumed-{k}.txt").read_text().splitlines()
        assert log.splitlines() == [s for s in rows if " main " in s][:30]
        commits = [s.split() for s in log.splitlines() if s.startswith("commit")]
        print("Stream", k, "·", len(before), "→", len(after), "terms")
        print("Checkpoint SHA256", hashlib.sha256(raw).hexdigest())
        for r in commits:
            print(
                f"  Round {int(r[2]) + 1:2} · {'hold' if r[3] == '99' else 'trial ' + r[3]} · loss {int(r[4]) / 1e12:.9f} · {r[5][:12]}"
            )
        print("Every private proposal, selection and resulting term reproduced.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stream", choices=range(3), type=int)
    opts = parser.parse_args()
    for k in range(3) if opts.stream is None else [opts.stream]:
        replay(k)
