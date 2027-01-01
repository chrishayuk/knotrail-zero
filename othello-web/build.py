"""Rebuild directly from the small export. Only Python stdlib and rustc."""

from pathlib import Path
import re
import json
import shutil
import subprocess
import sys
import tempfile

p = Path(__file__).resolve().parent
v = p / "v1"


def load(k):
    return json.loads((v / f"models/{k}.json").read_text())


def emit():
    d = [load("direct" + str(j)) for j in range(3)]
    q = load("persistence")
    g = load("graph")

    def show(k, typ, x):
        return "const " + k + ":" + typ + "=" + json.dumps(x, allow_nan=False) + ";\n"

    s = (
        show("W", "[f64;64]", load("leaf"))
        + show("EARLY", "&str", load("early"))
        + show("PROGRAM", "&str", q["program"])
        + show("PERSIST", "Weights", q["weights"])
        + show("TABLE", "[[i32;10];8]", g["table"])
        + show("GRAPH", f"[[i32;6];{len(g['terms'])}]", g["terms"])
    )
    for name, typ in [
        ("base", "&str"),
        ("consumer", "&str"),
        ("w", "[f64;57]"),
        ("extra", "[f64;31]"),
        ("cuts", "[f64;3]"),
    ]:
        s += show(
            "D_" + name.upper() if name == "w" else name.upper(),
            f"[{typ};3]",
            [t[name] for t in d],
        )
    for name, typ in [
        ("cut", "f64"),
        ("rules", "[[usize;7];24]"),
        ("bias", "[f64;15]"),
        ("w", "[f64;24]"),
    ]:
        s += show("L_" + name.upper(), f"[{typ};3]", [t["local"][name] for t in d])
    return s


def strip(raw):
    # Remove custom sections including name and compiler-producer details.
    assert raw[:8] == b"\0asm\1\0\0\0"
    buf = raw[:8]
    i = 8
    while i < len(raw):
        j = i
        i += 1
        n = 0
        b = 0
        while True:
            x = raw[i]
            i += 1
            n |= (x & 127) << b
            b += 7
            if x < 128:
                break
        i += n
        if raw[j]:
            buf += raw[j:i]
    assert i == len(raw)
    return re.sub(rb"/rustc/[a-f0-9]{40}/", b"/rustc/" + b"_" * 40 + b"/", buf)


def build():
    with tempfile.TemporaryDirectory() as f:
        dest = Path(f) / "src"
        shutil.copytree(p / "src", dest)
        (dest / "constants.rs").write_text(emit())
        sysroot = subprocess.check_output(
            ["rustc", "--print", "sysroot"], text=True
        ).strip()
        opts = [
            "--edition=2021",
            "--remap-path-prefix",
            sysroot + "=/rust",
            "-Ccodegen-units=1",
            "-Cpanic=abort",
            "-Cstrip=symbols",
            "-O",
            "--remap-path-prefix",
            str(dest) + "=/engine",
            "main.rs",
        ]
        if "--check" in sys.argv:
            subprocess.run(
                ["clippy-driver", *opts, "--emit=metadata", "-Dwarnings"],
                cwd=dest,
                check=True,
            )
        local = p / "local"
        local.mkdir(exist_ok=True)
        subprocess.run(["rustc", *opts, "-o", local / "native"], cwd=dest, check=True)
        subprocess.run(
            [
                "rustc",
                *opts,
                "--crate-type=cdylib",
                "--target=wasm32-unknown-unknown",
                "-o",
                "out.wasm",
            ],
            cwd=dest,
            check=True,
        )
        wasm = strip((dest / "out.wasm").read_bytes())
        path = v / "othello.wasm"
        if "--verify" in sys.argv:
            assert wasm == path.read_bytes()
        else:
            path.write_bytes(wasm)
        print("WASM bytes", len(wasm))


if __name__ == "__main__":
    build()
