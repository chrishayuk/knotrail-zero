"""One monitored process group. Resume immutable, hash-checked, assessment-only tasks."""

import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

lab = Path("work/night")
panels = ("c0", "o0", "c1", "o1")
tasks = [
    f"{stage}-{panel}" for stage in ("ends", "direct", "external") for panel in panels
] + ["prior"]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def atomic(p, obj):
    tmp = p.with_suffix(".partial")
    tmp.write_text(json.dumps(obj, sort_keys=True))
    tmp.replace(p)


def verify(folder, receipt):
    for name, expected in receipt.items():
        if sha(folder / name) != expected:
            raise ValueError(f"invalid checkpoint {name}")


def inputs():
    import qualification as q

    q.check_seal()
    files = [
        q.file(g, h, j)
        for g in q.games
        for h in range(q.histories)
        for j in range(q.blocks)
    ]
    files += [lab / f"{panel}-panel.json" for panel in panels] + [lab / "sealed.json"]
    return {f.name: sha(f) for f in files}


def worker(task):
    import qualification as q

    q.check_seal()
    if task == "prior":
        import runpy

        runpy.run_path("foundation/night/priorities.py", run_name="__main__")
        return
    stage, panel = task.split("-")
    g, j = panel
    if stage == "ends":
        q.endgames(g, int(j))
    else:
        q.contest(g, int(j), stage == "direct")


def outputs(task):
    if task == "prior":
        return [lab / "prior-frozen.json", lab / "prior-report.gz"]
    stage, panel = task.split("-")
    if stage == "ends":
        return [lab / f"{panel}-outcomes.gz"]
    rival = (
        "direct" if stage == "direct" else ("arena" if panel[0] == "c" else "uct300")
    )
    return [lab / f"{panel}-{rival}.json", *sorted(lab.glob(f"{panel}-{rival}-*.game"))]


def retry(name, run, log):
    for attempt in range(1, 4):
        try:
            run()
            log(name, attempt, "verified")
            return
        except (subprocess.CalledProcessError, OSError, ValueError) as err:
            log(name, attempt, str(err))
            if attempt == 3:
                raise
            time.sleep(0.2 * attempt)


def disposable():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        journal = []

        def run():
            subprocess.run([sys.executable, __file__, "--interrupt", tmp], check=True)

        retry("break", run, lambda *a: journal.append(a))
        assert len(journal) == 2 and (folder / "count").read_text() == "12"
        assert "SIGKILL" in journal[0][-1]
        saved = json.loads((folder / "checkpoint").read_text())
        verify(folder, saved)
        (folder / "block").write_text("corrupt")
        try:
            retry("tamper", lambda: verify(folder, saved), lambda *a: journal.append(a))
        except ValueError:
            assert len(journal) == 5
        else:
            raise RuntimeError("accepted corruption")
        print(journal, "PASS")


def interrupted(folder):
    checkpoint = folder / "checkpoint"
    block = folder / "block"
    if not checkpoint.exists():
        block.write_text("first")
        (folder / "count").write_text("1")
        atomic(checkpoint, {"block": sha(block)})
        (folder / "second.partial").write_text("unfinished")
        os.kill(os.getpid(), signal.SIGKILL)
    verify(folder, json.loads(checkpoint.read_text()))
    assert (folder / "second.partial").read_text() == "unfinished"
    atomic(folder / "second", 2)
    with (folder / "count").open("a") as f:
        f.write("2")


def main():
    import guard

    guard.cutoff = time.time() + 6 * 3600
    signal.signal(signal.SIGTERM, guard.stop)
    manifest = lab / "resume-inputs.json"
    state = lab / "resume-state.json"

    def log(*args):
        print(guard.stamp(), *args, flush=True)
        with (lab / "resume-events.jsonl").open("a") as f:
            print(json.dumps([guard.stamp(), *args]), file=f)

    try:
        done = json.loads(state.read_text()) if state.exists() else {}
        if not set(done) <= set(tasks):
            raise ValueError("unknown stage in checkpoint")
        hashes = inputs()
        trusted = Path(__file__).parent / "results/resume-inputs.json"
        if trusted.exists() and hashes != json.loads(trusted.read_text()):
            raise ValueError("input set differs from the frozen local receipt")
        if manifest.exists():
            if hashes != json.loads(manifest.read_text()):
                raise ValueError("inputs changed")
        else:
            atomic(manifest, hashes)
        for task in tasks:
            if task in done:
                if {p.name for p in outputs(task)} != set(done[task]):
                    raise ValueError(f"incomplete checkpoint for {task}")
                verify(lab, done[task])
                log(task, "reused")
                continue

            def run():
                verify(lab, hashes)
                if not guard.supervise("resume", ["--worker", task]):
                    raise SystemExit("STOP or deadline")
                verify(lab, hashes)
                receipt = {p.name: sha(p) for p in outputs(task)}
                verify(lab, receipt)
                done[task] = receipt
                atomic(state, done)

            retry(task, run, log)
        log("complete", len(done))
    except BaseException as err:
        log("FAILED", repr(err))
        raise


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    if sys.argv[1:] == ["--test"]:
        disposable()
    elif sys.argv[1:2] == ["--interrupt"]:
        interrupted(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["--worker"] and sys.argv[2] in tasks:
        worker(sys.argv[2])
    elif len(sys.argv) == 1:
        main()
    else:
        raise ValueError(sys.argv)
