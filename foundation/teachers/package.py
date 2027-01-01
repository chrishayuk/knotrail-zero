"""Recover each independent repository with no research inputs at play time."""

from students import *
import zipfile, tempfile


def package():
    out = H / "teachers.zip"
    pins = {}
    with zipfile.ZipFile(
        out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2
    ) as z:
        for path in [BIN, V / "policy.lib", Path("target/release/inspect")]:
            z.write(path)
        z.write(E / "runtime.py", "runtime.py")
        for h in range(6):
            for k in arms + ["high", "narrow"]:
                row = (
                    read(O / f"graphs{h}.gz")[k]
                    if k in arms
                    else read(O / f"{k}{h}.gz")
                )
                db = model(h, k)
                assert not Path(str(db) + "-wal").exists()
                pins[str(db)] = row["pin"]
                z.write(db)
        z.writestr("pins.json", json.dumps(pins))
    teacher = read(O / "teacher.gz")
    paths = [
        p + suffix[:i]
        for p, pair in zip(teacher["roots"], teacher["games"]["direct"], strict=True)
        for seat, (suffix, _) in enumerate(pair)
        for i in range(seat, len(suffix), 2)
    ]
    nominal = read(O / "selection.json")["arm"]
    with tempfile.TemporaryDirectory(dir=H) as tmp:
        with zipfile.ZipFile(out) as z:
            z.extractall(tmp)
        for path in [BIN, Path("target/release/inspect")]:
            (Path(tmp) / path).chmod(0o700)
        for h in range(6):
            choices = {}
            for k in arms + ["high", "narrow"]:
                db = model(h, k)
                assert hashfile(db) == hashfile(Path(tmp) / db)
                test = []
                if k == nominal:
                    for tag in ["hold", "external"]:
                        if not (O / (tag + ".gz")).exists():
                            continue
                        panel = read(O / (tag + ".gz"))
                        for pairs in panel["games"][h].values():
                            for p, pair in zip(panel["roots"], pairs, strict=True):
                                for seat, (suffix, _) in enumerate(pair):
                                    test.extend(
                                        (p + suffix[:i], int(suffix[i]))
                                        for i in range(seat, len(suffix), 2)
                                    )
                tests = paths + [p for p, _ in test]
                a = subprocess.check_output(
                    [sys.executable, "-I", "runtime.py", db, pins[str(db)]],
                    cwd=tmp,
                    text=True,
                    input="\n".join(tests) + "\n",
                )
                answers = list(map(int, a.split()))
                assert len(answers) == len(tests)
                assert answers[len(paths) :] == [v for _, v in test]
                choices[k] = answers[: len(paths)]
            write(O / f"replay{h}.gz", choices)
            print("cold", h, flush=True)
    sha = hashfile(out)
    (H / "teachers.sha256").write_text(sha + "  teachers.zip\n")
    print(out.stat().st_size, sha)


if __name__ == "__main__":
    package()
