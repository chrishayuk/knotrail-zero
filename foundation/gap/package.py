"""Local recovery of native players. Run all recorded screen decisions in isolation."""

import hashlib, zipfile, shutil
from install import *


def pack_graphs():
    dest = V / "graphs.zip"
    members = {
        str(f): f
        for f in (
            V / "museum",
            *[V / f"player{h}" for h in range(6)],
            V / "policy.lib",
            BIN,
            Path("target/release/inspect"),
        )
    }
    members["runtime.py"] = E / "runtime.py"
    receipts = [read(Z2 / f"pin{h}.gz") for h in range(6)]
    cases = [read(Z2 / f"{k}.gz") for k in ("hold", "screen")]
    with zipfile.ZipFile(
        dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=2
    ) as z:
        for name, src in members.items():
            assert not Path(str(src) + "-wal").exists()
            z.write(src, name)
        z.writestr(
            "pins.json",
            json.dumps(
                dict(
                    museum=(V / "pin").read_text(),
                    **{f"player{h}": x["pin"] for h, x in enumerate(receipts)},
                )
            ),
        )
    with tempfile.TemporaryDirectory(dir=V) as t:
        with zipfile.ZipFile(dest) as z:
            z.extractall(t)
        for n, f in members.items():
            assert hashfile(Path(t) / n) == hashfile(f)
        for f in [BIN, Path("target/release/inspect")]:
            (Path(t) / f).chmod(0o700)
        counts = []
        for h, item in enumerate(receipts):
            queries = []
            answers = []
            for data in cases:
                for tag in ("new", "versus"):
                    if tag not in data["games"][h]:
                        continue
                    for line, pair in zip(
                        data["roots"], data["games"][h][tag], strict=True
                    ):
                        for seat, (suffix, _) in enumerate(pair):
                            for j in range(seat, len(suffix), 2):
                                queries.append(line + suffix[:j])
                                answers.append(int(suffix[j]))
            result = subprocess.check_output(
                [sys.executable, "-I", "runtime.py", V / f"player{h}", item["pin"]],
                input="\n".join(queries) + "\n",
                text=True,
                cwd=t,
            )
            assert list(map(int, result.split())) == answers
            counts.append(len(queries))
            print(h, len(queries), flush=True)
        save(Z2 / "isolated.json", dict(decisions=counts))
    print(dest.stat().st_size, hashfile(dest))
    (V / "graphs.sha256").write_text(hashfile(dest) + "  graphs.zip\n")


if __name__ == "__main__":
    pack_graphs()
