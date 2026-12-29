"""Apply one input eligibility constraint to the archived greedy learner.

Build in scratch to leave the hash-locked earlier experiment reproducible.
At the endpoints both fitted tables and refitted scores must be byte identical.
"""

from pathlib import Path
import subprocess
import sys
from represent_models import check
from privileged_data import digest, save

root = Path("results/represent2")
lab = Path("work/represent2")
exe = lab / "depth"
caps = (1, 2, 3, 4, 8, 256)


def build():
    source = Path("examples/represent.rs")
    assert (
        f"{digest(source)}  {source}"
        in Path("results/represent/freeze.sha256").read_text().splitlines()
    )
    check(Path("results/represent/examples.sha256"))
    lab.mkdir(exist_ok=True)
    save(lab / "examples.txt", Path("work/represent/examples.txt").read_text())
    text = source.read_text()

    def edit(original, replacement):
        nonlocal text
        assert text.count(original) == 1, original
        text = text.replace(original, replacement)

    edit('"work/represent"', '"work/represent2"')
    edit("g: &[Grad], arm:", "g: &[Grad], depths: &[usize], cap: usize, arm:")
    edit("if refs[..level]", "if depths[id] >= cap || refs[..level]")
    edit(
        "let refs = select(&data, &g, arm, &mut rng);",
        """let refs = select(&data, &g, &depths, cap, arm, &mut rng);
        depths.push(1 + refs.map(|id| depths[id]).into_iter().max().unwrap());""",
    )
    edit(
        "let mut data = Examples::new(limit);",
        """let mut depths = vec![0; OBS];
    let cap: usize = std::env::var("CAP").unwrap().parse().unwrap();
    let mut data = Examples::new(limit);""",
    )
    p = lab / "depth.rs"
    p.write_text(text)
    subprocess.run(
        ["cargo", "build", "--lib", "--offline", "--release", "--locked"], check=True
    )
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            str(p),
            "-L",
            "dependency=target/release/deps",
            "--extern",
            "knotrail_zero=target/release/libknotrail_zero.rlib",
            "-o",
            str(exe),
        ],
        check=True,
    )


def trial(cap):
    import os
    import tempfile
    import resource
    import time

    path = lab / f"depth{cap}"
    path.mkdir(exist_ok=True)
    # Isolated path per cap, including for concurrent independent repetitions.
    with tempfile.TemporaryDirectory(dir=lab) as tmp:
        link = Path(tmp) / lab
        link.parent.mkdir()
        link.symlink_to(path.resolve(), target_is_directory=True)
        save(path / "examples.txt", (lab / "examples.txt").read_text())
        for stage in ["fit", "refit"]:
            start = time.monotonic()
            cpu = resource.getrusage(resource.RUSAGE_CHILDREN)
            run = subprocess.run(
                [str(exe.resolve()), stage, "recursive", "1024"],
                env={**os.environ, "CAP": str(cap)},
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            if run.returncode:
                raise RuntimeError(run.stderr)
            end = resource.getrusage(resource.RUSAGE_CHILDREN)
            timing = f"{time.monotonic() - start:.3f} real {end.ru_utime - cpu.ru_utime:.3f} user {end.ru_stime - cpu.ru_stime:.3f} sys {end.ru_maxrss} peak"
            print(cap, stage, timing, flush=True)
            save(path / f"{stage}.log", run.stdout)
            (path / f"{stage}.time").write_text(timing + "\n")
            if cap in (1, 256):
                suffix = "-1024.tables" if stage == "fit" else ".refit"
                base = "whole" if cap == 1 else "recursive"
                assert (path / ("recursive" + suffix)).read_bytes() == (
                    Path("work/represent") / (base + suffix)
                ).read_bytes()


if __name__ == "__main__":
    build()
    for cap in map(int, sys.argv[1:]) if sys.argv[1:] else caps:
        trial(cap)
