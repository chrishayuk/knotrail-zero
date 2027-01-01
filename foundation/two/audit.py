"""Offline audit of frozen models, qualification, tree receipts and complete games."""

import hashlib, gzip, json, statistics, subprocess, tempfile
from pathlib import Path

folder = Path(__file__).parent
results = folder / "results"


def load(name):
    path = results / name
    return json.loads(
        gzip.decompress(path.read_bytes())
        if name.endswith(".gz")
        else path.read_bytes()
    )


def check(g, root):
    exe = root / g
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            *(["--cfg", "disc"] if g == "o" else []),
            folder / "verify.rs",
            "-o",
            exe,
        ],
        check=True,
    )
    info = load(g + "-assessment.json")
    boards = load(g + "-boards.json")
    proof = load(g + "-proofs.gz")
    for label, actions in proof.items():
        data = "".join(
            f"{bytes(s).hex()} {seq}\n"
            for s, seq in zip(boards["ends"], actions, strict=True)
        )
        got = subprocess.check_output([exe], input=data, text=True).splitlines()
        assert len(got) == 128
        target = (
            info[label]
            if "/" not in label
            else info[label.split("/")[0]][int(label.split("/")[1])]["wins"]
        )
        assert [i for i, v in enumerate(got) if v == "1"] == target
    frozen = load("frozen.json")
    assert len(frozen) == 12
    for label, digest in frozen.items():
        if label[0] != g:
            continue
        assert (
            hashlib.sha256((results / (label + ".json")).read_bytes()).hexdigest()
            == digest
        )
        fit = load(label + ".json")
        old = set(info["original"])
        known = old
        for j, (r, t, m) in enumerate(
            zip(info[label], fit["steps"], fit["models"][1:], strict=True)
        ):
            q = t["qualification"]
            assert (
                r["accepted"]
                == t["accepted"]
                == (q["net"] > 0 and ("-net" in label or q["gross_loss"] == 0))
            )
            assert q["scored_pairs"] == 128
            if j:
                assert fit["steps"][j - 1]["revision"] == t["base"]
            assert m["entries"][:-1] == fit["models"][j]["entries"]
            assert m["entries"][-1]["rule"] == t["rule"]
            new = set(r["wins"])
            if t["accepted"]:
                assert f"{label}/{j}" in proof
            else:
                assert new == old
            assert (
                sorted(old - new) == r["lost"]
                and sorted(new - known) == r["novel"]
                and sorted((new - old) & known) == r["recovered"]
            )
            known = known | new
            old = new
    count = 0
    for opponent, players in info["matches"].items():
        games = load(f"{g}-{opponent}.gz")
        assert games.keys() == players.keys()
        for label, pairs in games.items():
            assert len(pairs) == 64
            data = []
            expected = []
            for start, pair in zip(boards["starts"], pairs, strict=True):
                assert len(pair) == 2
                prefix = "".join(map(str, start)) if g == "c" else bytes(start).hex()
                for i, (path, z) in enumerate(pair):
                    assert path.startswith(prefix)
                    data.append(g + " " + path + "\n")
                    expected.append(z * (-1) ** i)
            scores = [50 + 25 * sum(x[1] for x in pair) for pair in pairs]
            assert players[label]["pairs"] == scores
            assert round(statistics.mean(scores), 5) == players[label]["score"][0]
            assert expected == list(
                map(
                    int,
                    subprocess.check_output(
                        [root / "audit"], input="".join(data), text=True
                    ).splitlines(),
                )
            )
            count += len(expected)
    print(g, len(proof) * 128, "tree decisions and", count, "game replays passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        subprocess.run(
            [
                "rustc",
                "--edition=2021",
                "-O",
                folder.parent / "cup/audit.rs",
                "-o",
                root / "audit",
            ],
            check=True,
        )
        for g in "co":
            check(g, root)
