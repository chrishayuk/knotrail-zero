from taclib import *
sys.path.insert(0,str(P))
import learn, freeze, taclib

with tempfile.TemporaryDirectory(dir=W) as td:
    root = Path(td)
    (root / "extract").symlink_to((W / "extract").resolve())
    taclib.W = freeze.W = learn.W = root
    for h in range(6):
        learn.traces(h)
        freeze.acquire(h)
        print("reproduced", h, flush=True)
