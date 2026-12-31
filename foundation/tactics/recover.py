"""Portable cold process given only the native runtime and one pinned graph."""

from taclib import *
import zipfile, tempfile

prefix = """from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime
runtime.BIN=Path("target/release/tactical")
from runtime import *
import functools
W=Path("work/tactics")
mask=ct.CDLL("mask.lib" if sys.platform=="win32" else "./mask.lib").mask
mask.argtypes=[ct.c_char_p]
mask.restype=ct.c_int
"""
footer = """
db,pin,k=sys.argv[1:]
e=runtime.call('export',db,pin)
with subprocess.Popen([BIN,'base',db,pin],text=True,stdin=-1,stdout=-1) as base:
    def prior(p):
        print(p,file=base.stdin,flush=True)
        return base.stdout.readline().split()
    f=Policy(e,prior)
    for line in sys.stdin:
        p,_,plan=line.strip().partition(' ')
        m,q=f.decide(p,k,plan)
        print(str(m)+q)
    f.close()
    base.stdin.close()
"""


def package():
    src = (
        (P / "policy.py")
        .read_text()
        .split("from taclib import *")[1]
        .split("from contextlib import contextmanager")[0]
    )
    out = W / "tactics.zip"
    pins = {str(W / f"{h}.db"): bank(f"pin{h}")["pin"] for h in range(6)}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        for item in [binary, V / "policy.lib", W / "static.lib", *pins]:
            z.write(item)
        z.write(E / "runtime.py", "runtime.py")
        z.write(H / "mask.lib", "mask.lib")
        z.writestr("pins.json", json.dumps(pins))
        z.writestr("direct.py", prefix + src + footer)
    with tempfile.TemporaryDirectory(dir=W) as td:
        with zipfile.ZipFile(out) as z:
            z.extractall(td)
        (Path(td) / binary).chmod(0o700)
        for h, (db, pin) in enumerate(pins.items()):
            assert hashfile(Path(td) / db) == hashfile(Path(db))
            tests = []
            ans = []
            for p, pair in zip(bank("match"), bank("games" + str(h))["priority"]):
                for seat, (s, y, trace) in enumerate(pair):
                    plan = ""
                    for i, (_, rest) in zip(range(seat, len(s), 2), trace, strict=True):
                        tests.append(p + s[:i] + " " + plan)
                        ans.append(s[i] + rest)
                        plan = rest[1:] if rest and rest[0] == s[i + 1 : i + 2] else ""
            actual = subprocess.check_output(
                [sys.executable, "-I", "direct.py", db, pin, "priority"],
                cwd=td,
                input="\n".join(tests) + "\n",
                text=True,
            ).splitlines()
            assert actual == ans
            print("restored", h, len(ans), flush=True)
    (W / "tactics.sha256").write_text(hashfile(out) + "  tactics.zip\n")
    print(out.stat().st_size, hashfile(out))


if __name__ == "__main__":
    package()
