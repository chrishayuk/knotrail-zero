import numpy as np
from common import out, run, read
from learn import train


def records(k):
    turns = [list(map(int, r.split())) for r in read(out / f"teach-{k}.gz")]
    # Equal-occupancy ties are sorted by board in the archive. Restore pass first.
    turns.sort(key=lambda r: (r[0], r[1], r[4] != 64))
    inputs = "".join(f"{line[2]} {line[3]}\n" for line in turns).encode()
    results = run("engine", k, inputs).splitlines()
    for i, (line, row) in enumerate(zip(turns, results, strict=True)):
        game, _, a, b, *moves = line
        if i == 0 or game != turns[i - 1][0]:
            turn = 0
        data = np.fromstring(row, sep=" ").reshape(-1, 7)
        ms = data[:, 0].astype(int)
        assert ms.tolist() == [p for p in moves[::2] if p != 64]
        # Next board only reconstructs the move made, after the prediction.
        if i + 1 < len(turns) and game == turns[i + 1][0]:
            c, d = turns[i + 1][2:4]
            delta = (c | d) & ~(a | b)
            chosen = delta.bit_length() - 1 if delta else 64
            assert chosen in moves[::2] and delta.bit_count() <= 1
        else:
            chosen = moves[0]
        y = np.array(moves[1::2]) / 511
        yield game, turn, ms, data[:, 1:], (a | b).bit_count() / 64, y, chosen
        turn += 1


if __name__ == "__main__":
    for k in range(3):
        train(records(k), f"fit-{k}")
