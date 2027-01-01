"""Build the local review ZIP from a strict allowlist. Never read working archives."""

from pathlib import Path
import gzip
import hashlib
import json
import re
import zipfile
import argparse

here = Path(__file__).resolve().parent
version = "1.0.0"
prefix = "zero-othello-" + version
assets = "LICENSE.txt NOTICE.txt index.html othello.d.ts othello.js othello.wasm rust-notices.txt verify.js worker.js".split()
groups = {
    "data": (
        "json",
        "address benchmarks calibration checks decision edit game6077 heatmap inference interaction node305 persistence",
    ),
    "exhibits": (
        "html",
        "address decision game6077 heatmap inference interaction node305 persistence",
    ),
    "models": ("json", "direct0 direct1 direct2 early graph leaf persistence"),
}
assets += [
    f"{folder}/{name}.{ext}"
    for folder, (ext, names) in groups.items()
    for name in names.split()
]
extra = """README.md PROVENANCE.md RELEASE.md PILOT.md archive.mjs browsers.py build.py case.in cases.py challenge.py example.ts history.py package.py panel.py parity.py persistence.in scale.py score.py standalone.html standalone.py ui.py verify.mjs witness.py""".split()
extra += [
    "src/" + name + ".rs"
    for name in "blend channels dump game main mcts model observer policy relations rng".split()
]
extra += [
    "evidence/" + name
    for name in "metrics.json panel.json paths.json.gz protocol.json size-examples.gz witness.json".split()
]


def read(path):
    f = here / path
    assert f.is_file() and not f.is_symlink() and f.resolve() == f
    raw = f.read_bytes()
    clear = gzip.decompress(raw) if path.endswith(".gz") else raw
    forbidden = [
        b"/" + s + b"/"
        for s in (b"Users", b"home", b"tmp", b"private", b"Volumes", b"var/folders")
    ]
    assert not any(mark in clear for mark in forbidden), path
    if path.endswith(".wasm"):
        assert not re.search(rb"/rustc/[a-f0-9]{40}|rustc version|producers", raw)
    if path.endswith(".json"):
        json.loads(clear)
    return raw


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    items = {}
    for path in sorted(assets):
        b = read("v1/" + path)
        items[path] = dict(bytes=len(b), sha256=sha(b))
    assert (
        items["othello.wasm"]["sha256"]
        == json.loads(read("evidence/metrics.json"))["sha256"]
    )
    manifest = dict(
        version=version, status="local review only", reference="value", files=items
    )
    (here / "v1/manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    files = {
        p: read(p)
        for p in sorted(extra + ["v1/" + k for k in assets + ["manifest.json"]])
    }
    files["SHA256SUMS"] = "".join(
        sha(b) + "  " + name + "\n" for name, b in files.items()
    ).encode()
    (here / "SHA256SUMS").write_bytes(files["SHA256SUMS"])
    z = out / (prefix + ".zip")
    with zipfile.ZipFile(z, "w") as bundle:
        for name, b in files.items():
            info = zipfile.ZipInfo(prefix + "/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(
                info, b, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9
            )
    with zipfile.ZipFile(z) as bundle:
        assert len(bundle.namelist()) == len(files)
        for name, b in files.items():
            assert bundle.read(prefix + "/" + name) == b
    digest = sha(z.read_bytes())
    (out / (z.name + ".sha256")).write_text(digest + "  " + z.name + "\n")
    print(len(files), "files", z.stat().st_size, "bytes", digest)


if __name__ == "__main__":
    main()
