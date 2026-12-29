"""Compile common address expressions. Exhaustively check every float bit."""

from collections import Counter
from itertools import combinations
import struct
from pathlib import Path
import sys
import numpy as np
from represent2_depth import lab
from represent2_scores import table


def decode(path):
    with path.open("rb") as f:
        magic, kind, m, n = f.readline().split()
        assert magic == b"ZeroRelationsDiagnostic1"
        shapes = f.read(int(m) * 8)
        rows = []
        for _ in range(int(n)):
            depth = f.read(1)[0]
            assert 1 <= depth <= 6
            ids = list(struct.unpack(f"<{depth}H", f.read(2 * depth)))
            values = np.frombuffer(f.read(4 << (depth * 2)), "<u4")
            assert len(ids) == len(set(ids))
            rows.append((ids, values))
        assert not f.read()
    return kind.decode(), shapes, rows


def organize(rows):
    # A node concatenates fields as base-four digits. Replacing a common
    # unordered pair also changes axis order, so permute the readout exactly.
    inputs = sorted(set(i for ids, _ in rows for i in ids))
    names = {v: i for i, v in enumerate(inputs)}
    expansion = [[x] for x in inputs]
    programs = [[names[v] for v in ids] for ids, _ in rows]
    joins = []
    while True:
        counts = Counter(pair for p in programs for pair in combinations(sorted(p), 2))
        if not counts:
            break
        (a, b), uses = max(counts.items(), key=lambda k: (k[1], -k[0][0], -k[0][1]))
        if uses < 2:
            break
        target = len(expansion)
        joins.append((a, b))
        expansion.append(expansion[a] + expansion[b])
        for p in programs:
            if a in p and b in p:
                p.remove(a)
                p.remove(b)
                p.append(target)
    return inputs, expansion, joins, programs


def encode(a, lossy):
    if lossy:
        peak = float(np.abs(a.view("<f4")).max())
        unit = np.float32(peak / 127 if peak else 1)
        q = np.rint(a.view("<f4") / unit).clip(-127, 127).astype(np.int8)
        return b"Q" + struct.pack("<f", unit) + q.tobytes()
    present = a != 0
    sparse = np.packbits(present, bitorder="little").tobytes() + a[present].tobytes()
    dense = a.tobytes()
    return b"S" + sparse if len(sparse) < len(dense) else b"D" + dense


def compile_model(path, lossy=False):
    kind, shapes, rows = decode(path)
    inputs, expansion, joins, programs = organize(rows)
    header = f"RelationsPacked1 {kind} {len(shapes) // 8} {len(rows)} {len(inputs)} {len(joins)}\n"
    data = bytearray(header.encode() + shapes)
    data.extend(np.asarray(inputs, dtype="<u2").tobytes())
    data.extend(np.asarray(joins, dtype="<u2").tobytes())
    worst = 0.0
    for (ids, values), p in zip(rows, programs, strict=True):
        data.extend(bytes([len(p)]))
        data.extend(np.asarray(p, dtype="<u2").tobytes())
        axes = [ids.index(k) for t in p for k in expansion[t]]
        n = len(ids)
        codebook = values.reshape([4] * n).transpose(axes).flatten()
        encoded = encode(codebook, lossy)
        data.extend(encoded)
        # Decode independently, then enumerate every old address.
        if encoded[:1] == b"Q":
            restored = np.frombuffer(encoded[5:], "i1") * np.float32(
                struct.unpack("<f", encoded[1:5])[0]
            )
            restored = restored.view("<u4")
        elif encoded[:1] == b"S":
            end = 1 + (len(values) + 7) // 8
            bits = np.unpackbits(np.frombuffer(encoded[1:end], "u1"), bitorder="little")
            restored = np.zeros_like(values)
            restored[np.flatnonzero(bits)] = np.frombuffer(encoded[end:], "<u4")
        else:
            restored = np.frombuffer(encoded[1:], "<u4")
        original = np.arange(len(values))
        mapped = np.zeros_like(original)
        for i in axes:
            mapped = mapped * 4 + ((original >> (2 * (n - 1 - i))) & 3)
        if not lossy:
            assert np.array_equal(restored[mapped], values)
        worst = max(
            worst,
            float(np.max(np.abs(restored[mapped].view("<f4") - values.view("<f4")))),
        )
    out = Path(str(path) + (".q8" if lossy else ".packed"))
    if out.exists():
        assert out.read_bytes() == data
    else:
        out.write_bytes(data)
    raw = sum(len(x) for x, _ in rows)
    shortened = sum(map(len, programs))
    return [
        path.name,
        len(inputs),
        raw,
        len(joins),
        shortened,
        raw - len(rows),
        len(joins) + shortened - len(rows),
        sum(len(w) for _, w in rows),
        path.stat().st_size,
        len(data),
        worst,
    ]


def report(title, models):
    records = []
    for name in models:
        path = lab / name
        exact = compile_model(path)
        approx = compile_model(path, True)
        records.append(exact[:-1] + approx[-2:])
    table(
        title,
        "file fields input_reads shared_nodes grouped_reads old_joins new_joins addresses dense_bytes exact_bytes q8_bytes q8_max_abs",
        records,
    )


if __name__ == "__main__":
    report(sys.argv[1], sys.argv[2:])
