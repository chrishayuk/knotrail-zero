"""Retrospective opportunity on the actual played prefix before the first different action."""

from results import *
import subprocess, os, hashlib
from collections import Counter


def lookup(seq):
    path = r / "c-divergences.gz"
    if not path.exists():
        book = Path(os.getenv("RC2_PONS", "../../work/crossover")) / "7x6.book"
        assert (
            hashlib.sha256(book.read_bytes()).hexdigest()
            == "f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53"
        )
        questions = ["".join(str(v + 1) for v in bytes.fromhex(x)) for x in seq]
        answers = subprocess.check_output(
            ["work/rc2/pons", "-a", "-w", "-b", book],
            input="\n".join(questions) + "\n",
            text=True,
            timeout=180,
        )
        lines = {}
        for k, q, row in zip(seq, questions, answers.splitlines(), strict=True):
            key, *out = row.split()
            assert key == q and len(out) == 7
            lines[k] = [
                None if v == "-1000" else int(int(v) > 0) - int(int(v) < 0) for v in out
            ]
        path.write_bytes(gzip.compress(json.dumps(lines).encode(), mtime=0))
    scores = get(path.name)
    assert list(scores) == seq
    return scores


def report():
    old = get("c-old.gz")
    aliases = old["aliases"]
    caps = []
    for lo, hi in [(0, 7), (8, 13), (14, 19), (20, 25), (26, 31), (32, 41)]:
        rows = [(v, d) for p, d, v, _ in old["rows"] if lo <= len(p) // 2 <= hi]
        missed = [
            (v, d)
            for v, d in rows
            if v[d[aliases[0]["A"]]] < max(y for y in v if y != None)
        ]
        union = sum(
            max(v[k] for k in d) == max(y for y in v if y != None) for v, d in missed
        )
        caps.append([lo, hi, len(rows), len(missed), union])
    print("coverage", caps)
    assert sum(x[3] for x in caps) == 732
    arms = get("c-alias.json")
    cases = []
    for j in range(2):
        starts = get(f"c-test{j}.gz")
        for i in range(0, 256, 16):
            games = get(f"c-exam{j}-{i}.gz")
            for opening, (versus, _) in zip(starts[i : i + 16], games, strict=True):
                for h, d in enumerate(arms):
                    for seat, (old, new) in enumerate(
                        zip(versus[d["A"]], versus[d["select"]])
                    ):
                        if old[0] == new[0]:
                            continue
                        a, b = bytes.fromhex(old[0]), bytes.fromhex(new[0])
                        m = next(m for m, (x, y) in enumerate(zip(a, b)) if x != y)
                        assert m % 2 == seat and 8 <= 6 + m <= 25
                        cases.append(
                            [
                                j,
                                h,
                                seat,
                                opening + a[:m].hex(),
                                a[m],
                                b[m],
                                old[1],
                                new[1],
                            ]
                        )
    answers = lookup(sorted(set(z[3] for z in cases)))
    out = []
    for j in range(2):
        table = Counter()
        for k, h, seat, p, a, b, t, u in cases:
            if j != k:
                continue
            y = answers[p]
            change = "better" if y[b] > y[a] else "worse" if y[b] < y[a] else "same"
            outcome = "better" if u > t else "worse" if u < t else "same"
            table[change + "-" + outcome] += 1
        print(j, table)
        out.append(dict(table))
    put("opportunity.json", dict(caps=caps, first=out, distinct=len(answers)))


if __name__ == "__main__":
    report()
