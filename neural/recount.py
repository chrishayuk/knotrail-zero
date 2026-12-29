"""Replay all corrected pilot clocks at the exact simulation counts, outside timing."""

from pathlib import Path
import subprocess
import sys
from player import position, search
from external import ArenaNet


def replay(net, line, sims):
    root = search(net, [position(line)], sims)[0]
    stack = [root]
    hits = terminals = calls = 0
    while stack:
        node = stack.pop()
        if node.z is not None:
            hits += node.n
            terminals += 1
        else:
            calls += 1
            stack.extend(node.children.values())
    assert hits + calls == root.n == sims
    return root.choice(), hits, terminals, calls


def run(dest):
    net = ArenaNet()
    dest.mkdir(parents=True, exist_ok=True)
    root = Path("results/crossover")
    with subprocess.Popen(
        ["target/release/examples/terminal_visits"],
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    ) as child:
        for src in sorted([*root.glob("clock-*.txt"), *root.glob("extended-*.txt")]):
            target = dest / src.name
            if target.exists():
                continue
            tmp = target.with_suffix(".tmp")
            with tmp.open("w") as out:
                for r in src.read_text().splitlines():
                    ms, g, s, _, *turns = r.split()
                    for j, entry in enumerate(turns):
                        n = int(entry.split("/")[0])
                        prefix = s[: 6 + j]
                        if (int(g) + j) % 2:
                            print(n, prefix, file=child.stdin, flush=True)
                            a, h, t, e = map(int, child.stdout.readline().split())
                        else:
                            a, h, t, e = replay(net, prefix, n)
                        assert int(s[len(prefix)]) == a, (ms, g, prefix, a)
                        print(ms, g, j, h, t, e, file=out)
                    out.flush()
            tmp.replace(target)
            print("Replayed", src, flush=True)
    assert child.returncode == 0


if __name__ == "__main__":
    run(Path(sys.argv[1]))
