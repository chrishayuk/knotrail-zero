"""Offline Zero archives. Run create only with historical writers stopped.

create ARCHIVE BUILD_INPUTS   where BUILD_INPUTS holds zero.bundle, vendor, .cargo
restore ARCHIVE NEW_DIRECTORY EXPECTED_INDEX_SHA256
check NEW_DIRECTORY          SQLite checks on disposable copies, including WAL
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import zlib

SKIP = {"for-converter", "archives", "achievable"}
BLOCK = 1 << 20


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def inventory(build):
    rows = {}

    def collect(path, name):
        st = path.lstat()
        if stat.S_ISDIR(st.st_mode):
            for p in sorted(path.iterdir()):
                collect(p, name / p.name)
        else:
            require(stat.S_ISREG(st.st_mode), path)
            rows[str(name)] = (path, st.st_size, st.st_mtime_ns, st.st_mode,
                               st.st_dev, st.st_ino, st.st_ctime_ns)

    for path in sorted(Path("work").iterdir()):
        if path.name not in SKIP:
            collect(path, path)
    collect(build, Path("build"))
    for name in rows:
        if ".knotrail-" in name:
            require(name.split(".knotrail-")[0]+".knotrail" in rows, name)
    return rows


def create(archive, build):
    require(archive.parent.resolve() == Path("work/archives").resolve(), archive)
    require((build / "vendor").is_dir() and (build / ".cargo/config.toml").stat().st_size, build)
    revision = subprocess.check_output(
        ["git", "bundle", "list-heads", build / "zero.bundle", "HEAD"],
        text=True).split()[0]
    rows = inventory(build)
    temp = archive.with_name(archive.name + ".partial")
    require(not archive.exists(), archive)
    temp.mkdir(mode=0o700)
    objects = {}
    files = {}
    with (temp / "data").open("xb") as out:
        for i, (name, (p, size, mtime, mode, *_)) in enumerate(rows.items()):
            key = digest(p)
            files[name] = [key, size, mtime, stat.S_IMODE(mode)]
            if key not in objects:
                start = out.tell()
                z = zlib.compressobj(1)
                with p.open("rb") as src:
                    while buf := src.read(BLOCK):
                        out.write(z.compress(buf))
                    out.write(z.flush())
                objects[key] = [start, out.tell()-start]
            if i % 1000 == 0:
                print(i, name, out.tell(), flush=True)
    require(rows == inventory(build), "sources changed while packing")
    script = temp / "restore.py"
    shutil.copyfile(__file__, script)
    info = dict(version=1, revision=revision, files=files, objects=objects,
                excluded=sorted(SKIP), payload=digest(temp / "data"), script=digest(script))
    manifest = temp / "manifest.json"
    manifest.write_text(json.dumps(info, sort_keys=True, indent=1)+"\n")
    sha = digest(manifest)
    (temp / "SHA256SUMS").write_text(
        f"{sha}  manifest.json\n{info['payload']}  data\n{info['script']}  restore.py\n")
    require(not archive.exists(), archive)
    temp.rename(archive)
    print("index", sha, "files", len(files), "objects", len(objects))


def restore(archive, output, expected):
    path = archive / "manifest.json"
    require(digest(path) == expected, "wrong index")
    info = json.loads(path.read_text())
    require(info["version"] == 1 and digest(archive / "data") == info["payload"],
            "bad version or payload")
    output.mkdir(mode=0o700)
    with (archive / "data").open("rb") as src:
        for name, (key, size, mtime, mode) in info["files"].items():
            parts = Path(name).parts
            require(parts[0] in ("build", "work") and ".." not in parts and
                    list(parts[:2]) != ["work", "for-converter"], name)
            p = output / name
            p.parent.mkdir(parents=True, exist_ok=True)
            offset, remaining = info["objects"][key]
            src.seek(offset)
            dec = zlib.decompressobj()
            with p.open("xb") as f:
                while remaining:
                    chunk = src.read(min(BLOCK, remaining))
                    require(chunk, name)
                    remaining -= len(chunk)
                    f.write(dec.decompress(chunk, size-f.tell()+1))
                    require(f.tell() <= size, name)
                require(dec.eof and not dec.unused_data and f.tell() == size, name)
            require(digest(p) == key, name)
            p.chmod(mode & 0o777)
            os.utime(p, ns=(mtime, mtime))
    print("verified restored files", len(info["files"]), "revision", info["revision"])


def check(output):
    require((output / "build/zero.bundle").is_file(), "expected a restoration")
    count = wal = 0
    for db in sorted((output / "work").rglob("*.knotrail")):
        with tempfile.TemporaryDirectory() as tmp:
            for p in db.parent.glob(db.name+"*"):
                shutil.copyfile(p, Path(tmp)/p.name)
                wal += int(p.name.endswith("-wal") and p.stat().st_size > 0)
            conn = sqlite3.connect(Path(tmp)/db.name)
            try:
                require(conn.execute("pragma integrity_check").fetchall() == [("ok",)], db)
                require(not conn.execute("pragma foreign_key_check").fetchall(), db)
                count += 1
            finally:
                conn.close()
    require(count, "empty")
    print("SQLite", sqlite3.sqlite_version, "integrity and foreign key checks", count,
          "including nonempty WAL", wal)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["create", path, build]:
            create(Path(path), Path(build))
        case ["restore", path, dest, expected]:
            restore(Path(path), Path(dest), expected)
        case ["check", dest]:
            check(Path(dest))
        case _:
            sys.exit(__doc__)
