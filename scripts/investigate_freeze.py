"""Predict whether subsequent searches will contradict the proposed move."""

from hashlib import sha256
from pathlib import Path
from scipy.optimize import minimize
from scipy.special import expit
from investigate import Bank, lab, root
import numpy as np


def pilot(x, legal):
    a, b = [np.where(legal, x[:, :, i] / 10000.0, -2.0) for i in (0, 1)]
    avg = (a + b) / 2
    r = np.arange(len(a))
    top = avg.argmax(1)
    strength = avg[r, top]
    diff = np.abs(a - b)
    gap = strength - np.sort(avg, axis=1)[:, -2]
    disagree = a.argmax(1) != b.argmax(1)
    traits = np.column_stack(
        (
            np.ones(len(a)),
            strength,
            abs(strength),
            gap,
            disagree,
            diff[r, top],
            diff.max(1),
            ((avg >= strength[:, None] - 0.1) & legal).sum(1) / 7,
            legal.sum(1) / 7,
        )
    )
    return top, traits


def reversal(x, legal, top):
    late = np.where(legal, x[:, :, 2:6].mean(2), -20000)
    return late[np.arange(len(top)), top] < late.max(1) - 1000


def fit():
    xx = []
    yy = []
    for seed in (301001, 301002, 301003):
        b = Bank(seed)
        top, features = pilot(b.value, b.legal)
        take = (b.stage < 4) & (b.legal.sum(1) > 1)
        xx.append(features[take])
        yy.append(reversal(b.value, b.legal, top)[take])
    x = np.concatenate(xx)
    y = np.concatenate(yy)

    def fn(w):
        z = x @ w
        return (np.logaddexp(0, z) - z * y).sum() + 0.5 * w[1:] @ w[1:], x.T @ (
            expit(z) - y
        ) + np.r_[0, w[1:]]

    ans = minimize(
        fn, np.zeros(x.shape[1]), method="L-BFGS-B", jac=True, options={"ftol": 1e-13}
    )
    assert ans.success
    return ans.x


def write(file, text):
    path = root / file
    if path.is_file():
        assert path.read_text() == text
    else:
        path.write_text(text)


def manifest(file, paths):
    write(file, "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p}\n" for p in paths))


def main():
    write("predictor.txt", " ".join(f"{v:.7f}" for v in fit()) + "\n")
    models = sorted(root.glob("*.model"))
    assert len(models) == 144

    def vocab(path):
        return [row.split()[2:] for row in path.read_text().splitlines()[1:]]

    base = Path("results/championship/direct.model")
    for p in models:
        arm, width, seed, stage = p.stem.split("-")
        assert vocab(p) == vocab(
            base
            if width == "480"
            else Path(f"results/structure/structural-{seed}.model")
        )
    manifest(
        "students.sha256",
        [base, *models, root / "predictor.txt", root / "openings.txt"],
    )
    manifest(
        "rebuild.sha256",
        sorted([*lab.glob("bank-*.txt"), *lab.glob("*.bin"), *lab.glob("*.u8")]),
    )


if __name__ == "__main__":
    main()
