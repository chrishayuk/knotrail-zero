"""One shared stream for every new representation, no assessment actions."""

from privileged_data import lab as prior, split, key, save, digest
from pathlib import Path

root = Path("results/represent")
lab = Path("work/represent")

if __name__ == "__main__":
    lab.mkdir(exist_ok=True)
    p = prior / "fit.txt"
    assert (
        digest(p) == "2307b7639ac2384aa48037815208cacc7e4fa6ab2937c2f8e9a77f623d9cf0c6"
    )
    labels = dict(line.split() for line in p.read_text().splitlines())
    train, _ = split()
    starts = set(map(key, (root / "openings.txt").read_text().splitlines()))
    assert len(starts) == 512
    rows = []
    for seed, _, line in train:
        game, s, *_ = line.split()
        assert key(s[:6]) not in starts
        vals = labels[s]
        best = max(vals, key="XLDW".index)
        mask = "".join("X" if c == "X" else str(int(c == best)) for c in vals)
        if "0" not in mask:
            continue
        assert "1" in mask
        rows.append(f"{game} {s} {mask}\n")
        mirror = s.translate(str.maketrans("0123456", "6543210"))
        rows.append(f"{game} {mirror} {mask[::-1]}\n")
    assert len(train) == 73989 and len(rows) == 71382
    save(lab / "examples.txt", "".join(rows))
    save(
        root / "examples.sha256",
        f"{digest(lab / 'examples.txt')}  {lab}/examples.txt\n",
    )
