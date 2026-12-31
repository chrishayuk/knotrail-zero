"""Re-enumerate the baseline source tree. This is a path inventory, not dynamic reachability."""

from collections import Counter
from pathlib import Path
import subprocess

start = "1d1f66982738a58a112e9e4ff1e9cbe212121937"


def group(p):
    if p.startswith("search-study/"):
        name = p.split("/")[1]
        return "study/" + ("top" if "." in name else name)
    if p.startswith("src/bin/zero/retain/"):
        return "zero/retention-archive"
    if p.startswith("src/bin/"):
        return "zero/" + p.split("/")[2].split(".")[0]
    if p.startswith("src/"):
        return "library/" + p.split("/")[1].split(".")[0]
    return p.split("/")[0]


def inventory():
    paths = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", start], text=True
    ).splitlines()
    count = Counter(
        (group(p), Path(p).suffix) for p in paths if p.endswith((".rs", ".py"))
    )
    lines = ["area\tRust\tPython"]
    for area in sorted(set(x for x, _ in count)):
        lines.append(f"{area}\t{count[area,'.rs']}\t{count[area,'.py']}")
    lines.append(
        f"total\t{sum(n for (a,e),n in count.items() if e=='.rs')}\t{sum(n for (a,e),n in count.items() if e=='.py')}"
    )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(inventory(), end="")
