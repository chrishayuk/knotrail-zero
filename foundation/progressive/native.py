"""Export a piecewise additive player to the existing DEPTH binary. Check its actual decisions."""

from play import *
import hashlib


def export(h, arm, policy):
    chain, gate = policy
    assert gate == "always"
    end = []
    for e in range(1, 33):
        if e == 32 or chain[e] != chain[e + 1]:
            terms = specs[chain[e]] or []
            end.append(
                f"{e} {len(terms)} "
                + " ".join(str(t) for row in terms for t in row)
                + "\n"
            )
    file = X / f"{h}-{arm}.txt"
    file.write_text("".join(end))
    return file


def collect(h, arm):
    results = {}

    def add(root, seat, path):
        for i in range(2 * seat, len(path), 4):
            p = root + path[:i]
            m = int(path[i : i + 2], 16)
            assert results.setdefault(p, m) == m

    for name, paths in read(R / "exam.gz").items():
        if name == "local":
            continue
        idx = read(R / f"{name}.json")[h][arm]
        for j in range(0, len(paths), 16):
            block = read(R / f"{name}-{j}.gz")
            for r in block:
                for seat, side in enumerate(r["seats"]):
                    add(r["root"], seat, side["games"][idx][0])
                    if "head" in side and arm != "six":
                        add(
                            r["root"],
                            seat if arm == "learned" else 1 - seat,
                            side["head"][h][0],
                        )
    return results


if __name__ == "__main__":
    receipts = []
    for h in range(6):
        players = load_fit(h, True)
        for arm in ["six", "rc", "learned"]:
            file = (
                export(h, arm, players[arm])
                if arm == "learned"
                else X / f"{h}-{6 if arm=='six' else 16}.txt"
            )
            targets = collect(h, arm)
            answers = subprocess.check_output(
                [work / "o-player", file],
                input="".join(k + "\n" for k in targets),
                text=True,
            )
            assert list(map(int, answers.split())) == list(targets.values())
            receipts.append(
                dict(
                    h=h,
                    arm=arm,
                    sha=hashlib.sha256(file.read_bytes()).hexdigest(),
                    decisions=len(targets),
                    bytes=file.stat().st_size,
                )
            )
            print(h, arm, len(targets), flush=True)
    save(R / "native.json", receipts)
