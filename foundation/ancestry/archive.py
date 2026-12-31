"""Local recovery of frozen Learn graphs outside the public checkout."""

from origins import lab, fetch, pin, exe
from pathlib import Path
import tempfile
import hashlib
import zipfile
from paired import request


def main():
    dest = lab / "evidence.zip"
    models = {
        k: n
        for h in range(6)
        for k, n in fetch(f"model{h}")["nodes"].items()
        if n["model"]
    }
    if not dest.exists():
        tmp = dest.with_suffix(".part")
        with zipfile.ZipFile(tmp, "w") as z:
            for k in sorted(models):
                z.write(lab / (k + ".core.gz"), k + ".core.gz")
            z.write(exe, "authority")
        tmp.replace(dest)
    import gzip

    with tempfile.TemporaryDirectory(dir=lab) as d, zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and len(z.namelist()) == len(models) + 1
        assert hashlib.sha256(z.read("authority")).hexdigest() == pin
        for i, k in enumerate(sorted(models)):
            b = z.read(k + ".core.gz")
            assert b == (lab / (k + ".core.gz")).read_bytes()
            if i % 40 == 0:
                db = Path(d) / str(i)
                db.write_bytes(gzip.decompress(b))
                model = models[k]["model"]
                rec = request(db, "read", pin=model["pin"])
                assert (
                    model["selected"] == rec["selected"]
                    and model["scores"] == rec["scores"]
                )
    print(
        "Verified local graph archive",
        len(models),
        dest.stat().st_size,
        hashlib.sha256(dest.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    main()
