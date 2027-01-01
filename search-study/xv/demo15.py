"""Export aggregate prerecorded results from the two independent streams."""

import json, gzip
from pathlib import Path

root = Path(__file__).resolve().parent


def load(file):
    p = root / "results" / file
    return json.loads(
        gzip.decompress(p.read_bytes()) if file.endswith(".gz") else p.read_bytes()
    )


def main():
    metrics = load("metrics.gz")
    offsets = load("offsets.json")
    data = {}
    for panel, record in metrics.items():
        stream = panel[-1]
        data[panel] = dict(
            keys=record["keys"],
            best=record["best"]["points"],
            harm=record["harm"],
            gain=record["gain"],
            uniform=record["uniform"],
            methods={
                k: dict(
                    points=v["value"],
                    counts=v["quotas"],
                    kept=v["kept"],
                    prevented=v["prevented"],
                )
                for k, v in record["methods"].items()
            },
            observations=[offsets[f"{stream}-{k}"] for k in record["keys"]],
        )
    (root / "Calibration.html").write_text(
        (root / "Calibration.template")
        .read_text()
        .replace("@@DATA@@", json.dumps(data, separators=(",", ":")))
    )


if __name__ == "__main__":
    main()
