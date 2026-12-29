"""Scratch-only exact labels on existing self-play. Never write to competitive paths."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

lab = Path("work/privileged")
root = Path("results/privileged")
base = Path("results/championship/direct.model")
seeds = (301001, 301002, 301003)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def save(p, text):
    if p.exists():
        assert p.read_text() == text, p
    else:
        p.write_text(text)


def key(s):
    b = [""] * 7
    for i, c in enumerate(s):
        b[int(c)] += "AB"[i % 2]
    return tuple(min(b, b[::-1]))


def public():
    path = Path("work/crossover/pons.json")
    assert (
        digest(path)
        == "edcbaeffc064382b909bd9ea9eee97ba3b1d1ec3dc6c5ad5806d089b620e9762"
    )
    return [r["moves"] for r in json.loads(path.read_text())["positions"]]


def split():
    excluded = set(map(key, public()))
    train, test = [], []
    known = set()
    for seed in seeds:
        for i, line in enumerate(
            Path(f"work/zero-iii/path-{seed}.txt").read_text().splitlines()
        ):
            game, s, *_ = line.split()
            if int(game) >= 1024:
                test.append(s)
            elif key(s) not in excluded:
                train.append((seed, i, line))
                known.add(key(s))
    assert not known.intersection(
        map(key, (root / "openings.txt").read_text().splitlines())
    )
    held = []
    for s in test:
        k = key(s)
        if k not in known and k not in excluded:
            held.append(s)
            known.add(k)
    return train, held


def solve(batch):
    ids = [s.translate(str.maketrans("0123456", "1234567")) for s in batch]
    proc = subprocess.run(
        ["./pons", "-w", "-a"],
        cwd="work/crossover",
        input="\n".join(ids) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    out = []
    for s, k, line in zip(batch, ids, proc.stdout.splitlines(), strict=True):
        actual, *scores = line.split()
        assert actual == k and len(scores) == 7
        v = "".join(
            "X" if a == -1000 else "LDW"[(a > 0) - (a < 0) + 1]
            for a in map(int, scores)
        )
        assert all((c == "X") == (s.count(str(i)) == 6) for i, c in enumerate(v))
        out.append(s + " " + v + "\n")
    return "".join(out)


def label(name, seq):
    seq = list(dict.fromkeys(seq))
    print(name, len(seq), flush=True)
    with ThreadPoolExecutor(5) as pool:
        data = "".join(
            pool.map(solve, [seq[i : i + 512] for i in range(0, len(seq), 512)])
        )
    save(lab / (name + ".txt"), data)
    # Exact values propagate across actual consecutive decisions with reversed sign.
    rows = dict(r.split() for r in data.splitlines())
    checked = 0
    seen = {}
    for s, v in rows.items():
        if s[:-1] in rows:
            assert (
                rows[s[:-1]][int(s[-1])]
                == "WDL"[max("LDW".index(c) for c in v if c != "X")]
            )
            checked += 1
        b = [""] * 7
        for i, c in enumerate(s):
            b[int(c)] += "AB"[i % 2]
        canonical = v if b <= b[::-1] else v[::-1]
        assert seen.setdefault(key(s), canonical) == canonical
    print("checked", checked, "unique boards", len(seen), flush=True)


if __name__ == "__main__":
    lab.mkdir(exist_ok=True)
    assert (
        digest(Path("work/crossover/7x6.book"))
        == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
    )
    train, held = split()
    print(len(train), len(held), flush=True)
    label("fit", [r.split()[1] for _, _, r in train])
    label("holdout", held)
