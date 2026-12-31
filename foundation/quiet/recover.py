"""Rebuild the six graphs, then run in an isolated process without the compiler, training data or solver."""

from runner import *
import persist, tempfile, zipfile

prefix = """from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime
runtime.BIN=Path("target/release/quiet")
from runtime import *
import functools

mask=ct.CDLL("mask.lib" if sys.platform=="win32" else "./mask.lib").mask
mask.argtypes=[ct.c_char_p]
mask.restype=ct.c_int
"""


main = """
from play import *
db,pin=sys.argv[1:]
with player(db,pin) as (_,original,e):
    prog=e["quiet"]
    ix=index_program(prog)
    f=Forest(e["models"]["old"])
    for line in sys.stdin:
        p,t=json.loads(line)
        if t is not None: result=follow(prog,t,int(p[-1]))
        else:
            z=f.scores(p)
            a=choose(z,original(p,None),e["plan"]["fallback"])
            result=choose_step(prog,recognise(ix,p),a,z,mask(p.encode()),'combined')
        print(json.dumps(result))
"""


def package():
    with tempfile.TemporaryDirectory(dir=X) as d:
        persist.X = Path(d)
        for h in range(6):
            persist.install(h)
        persist.X = X
    pins = {str(X / f"{h}.db"): getq(f"graph{h}")["pin"] for h in range(6)}
    out = X / "quiet.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        for item in [exe, V / "policy.lib", *pins]:
            z.write(item)
        z.write(E / "runtime.py", "runtime.py")
        z.write(H / "mask.lib", "mask.lib")
        z.write(Q / "play.py", "play.py")
        z.writestr("pins.json", json.dumps(pins))
        z.writestr("direct.py", prefix + main)
    counts = []
    with tempfile.TemporaryDirectory(dir=X) as d:
        with zipfile.ZipFile(out) as z:
            z.extractall(d)
        (Path(d) / exe).chmod(0o700)
        for h, (db, pin) in enumerate(pins.items()):
            assert hashfile(Path(d) / db) == hashfile(Path(db))
            tests = []
            ans = []
            for p, pair in zip(
                getq("starts"), getq("games" + str(h))["combined"], strict=True
            ):
                for seat, (s, y, trace) in enumerate(pair):
                    t = None
                    for i, (_, token) in zip(
                        range(seat, len(s), 2), trace, strict=True
                    ):
                        tests.append(json.dumps([p + s[:i], t]))
                        ans.append([int(s[i]), token])
                        t = token
            actual = subprocess.check_output(
                [sys.executable, "-I", "direct.py", db, pin],
                cwd=d,
                input="\n".join(tests) + "\n",
                text=True,
            )
            assert list(map(json.loads, actual.splitlines())) == ans
            counts.append(len(ans))
            print("restored", h, len(ans), flush=True)
    put("cold", counts)
    (X / "quiet.sha256").write_text(hashfile(out) + "  quiet.zip\n")
    print(out.stat().st_size, hashfile(out))


if __name__ == "__main__":
    package()
