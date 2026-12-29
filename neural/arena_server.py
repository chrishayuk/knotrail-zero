"""Extended Arena server. The old three-player server stays frozen for the pilot."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from external import ArenaNet  # noqa: E402
from serve import think, load, SIZES  # noqa: E402


def opponent(name):
    if name in SIZES:
        return load(name, HERE / f"{name}.npz")
    if name != "ARENA":
        raise ValueError("Unknown player")
    base = HERE if HERE.name == "Neural" else HERE.parent / "work/crossover"
    if not (base / "arena.pt").is_file():
        raise ValueError(
            "ARENA weights missing. Run scripts/fetch-arena.sh then arena/build.sh."
        )
    return ArenaNet(base)


def main():
    players = {}
    for request in sys.stdin:
        try:
            name, line, sims = json.loads(request)
            if name not in players:
                players[name] = opponent(name)
            answer = think(players[name], line, sims)
            print(json.dumps(answer, allow_nan=False), flush=True)
        except Exception as e:
            print(json.dumps({"error": str(e)}), flush=True)


if __name__ == "__main__":
    main()
