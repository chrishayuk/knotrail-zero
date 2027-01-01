"""Generate the inherited rule/score adapters in a clean checkout. No old refitting."""

from pathlib import Path
import subprocess
import sys

here = Path("search-study/vi")


def run(*args):
    subprocess.run([sys.executable, *args], check=True)


for folder in ("iii", "use", "consume", "vi"):
    (Path("work") / folder).mkdir(exist_ok=True, parents=True)
run("search-study/use/build.py")
run(
    "-c",
    "import sys; sys.path.insert(0,'search-study/consume'); import lessons; lessons.build()",
)
run(here / "exam_build.py")
run(here / "build.py")
run(here / "build.py", "--gate")
run(here / "build.py", "--reuse")
