"""Recompute the illustrated VALUE feature from raw board geometry."""

from pathlib import Path
import json
import gzip

here = Path(__file__).resolve().parent
records = here / "results"


def field(board):
    # VALUE 1, zero-based move-term 40 from BASE[0]. Mask 14 includes off-board.
    def empty(y, x):
        return 0 <= x < 8 and 0 <= y < 8 and board[y * 8 + x] == "."

    return sum(
        1 << (8 * y + x)
        for y in range(8)
        for x in range(8)
        if not empty(y - 2, x + 3)
        and empty(y, x + 1)
        and empty(y + 1, x - 1)
        and empty(y + 1, x + 1)
        and not empty(y + 3, x - 3)
    )


def render():
    data = json.loads((records / "examples.json").read_bytes())
    with gzip.open(records / "exam8.gz") as f:
        panel = json.load(f)
    for row in data["sample"]:
        m = field(row["board"])
        assert m == panel[row["opening"]][2][row["seat"]][4][40]
        read = row["readings"][7]
        for k, a in enumerate(row["actions"]):
            y, x = divmod(a, 8)
            near = [
                q
                for q in range(64)
                if (abs(y - q // 8), abs(x - q % 8)) in [(4, 0), (0, 4)]
            ]
            assert read["near"][k] == near and read["hits"][k] == [
                q for q in near if m >> q & 1
            ]
        assert int(len(read["hits"][0]) > len(read["hits"][1])) == row["bits"][7]
    (here / "Observe.html").write_text(
        (here / "view.template").read_text().replace("__DATA__", json.dumps(data))
    )


if __name__ == "__main__":
    render()
