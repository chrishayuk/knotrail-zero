"""Rebuild each native revision, then run both primaries in an isolated process."""

from freeze import *
import freeze as persist
import base as lab
import tempfile, zipfile

worker = """from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime
runtime.BIN=Path("target/release/relation")
from runtime import *
from direct import grade,compile_policy
from link import Join,decide,dispatch
mask=ct.CDLL("./mask.lib").mask
mask.argtypes=[ct.c_char_p]
mask.restype=ct.c_int
db,pin=sys.argv[1:]
with player(db,pin) as (_,original,e):
    g=e["roles"]
    m=Join(g)
    w=compile_policy(g)
    f=Forest(e["models"]["old"])
    for line in sys.stdin:
        p,t,k=json.loads(line)
        flags=mask(p.encode())
        z=f.scores(p)
        a=choose(z,original(p,None),e["plan"]["fallback"])
        if t is not None:
            if isinstance(t,list) and isinstance(t[0],int):t=tuple(t)
            result=dispatch(t,int(p[-1]),flags)
        elif k==0:result=decide(m(p,a),0,a,z,flags)
        else:result=grade(w,p,a,flags)[0][3],None
        print(json.dumps([a,*result]))
"""


def package():
    with tempfile.TemporaryDirectory(dir=folder) as d:
        persist.folder = Path(d)
        for h in range(6):
            persist.install(h)
        persist.folder = folder
    pins = {str(folder / f"{h}.db"): lab.get(f"graph{h}")["pin"] for h in range(6)}
    out = folder / "consumers.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        for item in [
            exe,
            V / "policy.lib",
            *pins,
            *folder.glob("*.db.*.pack"),
            folder / "join.lib",
        ]:
            z.write(item)
        z.write(E / "runtime.py", "runtime.py")
        z.write(H / "mask.lib", "mask.lib")
        for x in ["direct", "link"]:
            z.write(lab.here / f"{x}.py", x + ".py")
        z.write(ar.here / "bindings.py", "bindings.py")
        z.writestr("pins.json", json.dumps(pins))
        z.writestr("player.py", worker)
    counts = []
    with tempfile.TemporaryDirectory(dir=folder) as d:
        with zipfile.ZipFile(out) as z:
            z.extractall(d)
        (Path(d) / exe).chmod(0o700)
        for h, (db, pin) in enumerate(pins.items()):
            tests = []
            ans = []
            gs = lab.get(f"games{h}")
            for k in [0, 8]:
                for p, pair in zip(lab.get("starts"), gs[k], strict=True):
                    for seat, (s, y, log) in enumerate(pair):
                        t = None
                        for i, (a, token) in zip(
                            range(seat, len(s), 2), log, strict=True
                        ):
                            tests.append(json.dumps([p + s[:i], t, k]))
                            ans.append([a, int(s[i]), token])
                            t = token
            actual = subprocess.check_output(
                [sys.executable, "-I", "player.py", db, pin],
                cwd=d,
                input="\n".join(tests) + "\n",
                text=True,
            )
            assert list(map(json.loads, actual.splitlines())) == ans
            counts.append(len(ans))
            print("cold", h, len(ans), flush=True)
    lab.save("cold", counts)
    (folder / "consumers.sha256").write_text(hashfile(out) + "  consumers.zip\n")


if __name__ == "__main__":
    package()
