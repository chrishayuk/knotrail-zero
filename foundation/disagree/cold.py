from common4 import *
import zipfile

out = J / "graphs.zip"
pins = {}
frag = Path("target/release/fragment")
with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2) as z:
    for f in [BIN, frag, V / "policy.lib", J / "static.lib"]:
        z.write(f)
    for f in [A / "portable.py", E / "runtime.py"]:
        z.write(f, f.name)
    for h in range(6):
        for k in arms + ["prefix", "first", "fragment"]:
            db = path(h, k)
            pins[str(db)] = read(L / f"{k}{h}.gz")["pin"]
            z.write(db)
    z.writestr("pins.json", json.dumps(pins))
panel = read(L / "transfer.gz")
hold = read(L / "hold.gz")
with tempfile.TemporaryDirectory(dir=J) as td:
    with zipfile.ZipFile(out) as z:
        z.extractall(td)
    for f in [BIN, frag]:
        (Path(td) / f).chmod(0o700)
    for h in range(6):
        n = 0
        for k in arms + ["prefix", "first", "fragment"]:
            db = path(h, k)
            assert hashfile(db) == hashfile(Path(td) / db)
            script = "runtime.py"
            lines = ["154005545443333"]
            ans = None if k == "first" else [4 - 1] if k != "fragment" else []
            if k == "pair":
                for pairs in hold["games"][h].values():
                    for p, pair in zip(read(L / "hold-roots.gz"), pairs, strict=True):
                        for j, (s, _) in enumerate(pair):
                            for i in range(j, len(s), 2):
                                lines.append(p + s[:i])
                                ans.append(int(s[i]))
                                n += 1
            if k == "fragment":
                script = "portable.py"
                lines = panel["roots"]
                ans = list(map(int, panel["moves"]))
                for i, hits, choices in panel["matches"]:
                    ans[i] = choices[h]
            output = subprocess.check_output(
                [sys.executable, "-I", script, db, pins[str(db)]],
                text=True,
                input="\n".join(lines) + "\n",
                cwd=td,
            )
            if ans is not None:
                assert list(map(int, output.split())) == ans
        print("cold decisions", h, n, len(panel["roots"]), flush=True)
sha = hashfile(out)
(J / "graphs.sha256").write_text(sha + "  graphs.zip\n")
print(out.stat().st_size, sha)
