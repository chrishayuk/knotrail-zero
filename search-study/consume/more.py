"""Independent experience, seeded before any stronger-parent fit."""

from shared_v import work, res, store, table
import subprocess
import gzip
import shutil


def generate():
    src = work / "more"
    src.mkdir(exist_ok=True)
    for p in (work / "port").glob("*.rs"):
        shutil.copyfile(p, src / p.name)
    p = src / "channels.rs"
    s = p.read_text()
    i = s.index("pub fn teacher(")
    j = s.index("\n}", i)
    t = s[i:j]
    for a, b in [
        ("games: 128", "games: 256"),
        ("sims: 512", "sims: 1024"),
        ("784006 + k", "802031 + k"),
    ]:
        assert t.count(a) == 1
        t = t.replace(a, b)
    p.write_text(s[:i] + t + s[j:])
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-C",
            "codegen-units=1",
            "-O",
            "main.rs",
            "-o",
            "play",
        ],
        cwd=src,
        check=True,
    )
    report = []
    for k in range(3):
        f = f"more-{k}.gz"
        if not (res / f).exists():
            raw = subprocess.check_output([src / "play", "teacher", str(k)])
            store(f, gzip.compress(raw, mtime=0))
        rows = [
            list(map(int, r.split()))
            for r in gzip.open(res / f, "rt")
            if len(r.split()) >= 8
        ]
        assert {r[0] for r in rows} == set(range(256))
        assert all(sum(r[5::2]) == 1023 for r in rows)
        report.append([k, 802031 + k, len(rows), sum(r[0] < 192 for r in rows)])
        print(report[-1], flush=True)
    table("more.csv", "stream seed boards discovery", report)


if __name__ == "__main__":
    generate()
