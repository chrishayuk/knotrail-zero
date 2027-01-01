"""Compare complete ancestral DAGs in the restored bundle without changing refs."""

import io
import subprocess
import sys
from pathlib import Path

path = Path(sys.argv[1])


def git(*args):
    return subprocess.check_output(["git", "-C", str(path), *args]).decode()


def graph(ref):
    return [
        line.split()
        for line in git(
            "rev-list", "--topo-order", "--reverse", "--parents", ref
        ).splitlines()
    ]


old_ref, new_ref = sys.argv[2:] or ("pre-rewrite-a11d13d", "a4fbc8d")
before = graph(old_ref)
after = graph(new_ref)
assert len(before) == len(after)
commits = list(dict.fromkeys(k for k, *_ in before + after))
batch = io.BytesIO(
    subprocess.check_output(
        ["git", "-C", str(path), "cat-file", "--batch"],
        input="".join(k + "\n" for k in commits).encode(),
    )
)
contents = {}
for k in commits:
    key, kind, size = batch.readline().decode().split()
    assert key == k and kind == "commit"
    contents[k] = batch.read(int(size)).decode()
    assert batch.read(1) == b"\n"
assert not batch.read()
pairs = {}
changed = 0
for (old, *p), (new, *q) in zip(before, after, strict=True):
    assert [pairs[i] for i in p] == q
    pairs[old] = new
    if old == new:
        continue

    def data(key):
        h, body = contents[key].split("\n\n", 1)
        return [s for s in h.splitlines() if not s.startswith("parent ")], body

    (a, x), (b, y) = data(old), data(new)
    assert a == b
    if x != y:
        changed += 1
        print(
            old[:7],
            new[:7],
            [s.split(":")[0] for s in x.splitlines() if s and s not in y.splitlines()],
        )
        assert (
            "\n".join(
                s for s in x.splitlines() if not s.lower().startswith("co-authored-by:")
            ).strip()
            == y.strip()
        )
print(
    len(pairs),
    "ancestral commits,",
    sum(i != j for i, j in pairs.items()),
    "ids changed,",
    changed,
    "messages changed",
)
