"""Bigger budgets, compact controls and comparison of learned decision lists."""

from represent2_fit import Arm, batch, lab, moves
from represent2_scores import development, table
from represent2_rules import gate
from represent2_mine import exe

fits = {
    "large-six": Arm("spread", size=512, order=6, passes=8),
    "large-tree": Arm("mixed", size=512, order=8, passes=8, method="tree"),
    "fast-tree": Arm("mixed", size=128, order=8, method="tree"),
    "shallow-tree": Arm("mixed", size=256, order=5, method="tree"),
    "tree-spread": Arm("spread", order=8, method="tree"),
    "half-five": Arm("spread", size=128, order=5),
    "half-four": Arm("spread", size=128),
    "small-mixed": Arm("mixed", size=64),
    "small-raw": Arm("raw", size=64),
}


def run():
    batch("expanded", fits)
    dev = development()
    rows = []
    for name, kind in [
        ("six-256", "spread"),
        ("tree-mixed", "mixed"),
        ("large-six", "spread"),
        ("large-tree", "mixed"),
        ("fast-tree", "mixed"),
        ("small-mixed", "mixed"),
    ]:
        rule = (
            gate(kind, 0)
            if not (lab / f"gate-{kind}-0.rules").exists()
            else f"gate-{kind}-0"
        )
        for ext in (".initial", ""):
            path = lab / (name + ".diag" + ext)
            correct = moves(
                [exe, "play", str(path), "share", str(lab / (rule + ".rules"))], dev
            )
            rows.append(
                [
                    rule,
                    name,
                    ext == ".initial",
                    True,
                    "-",
                    correct,
                    len(dev),
                    round(100 * correct / len(dev), 4),
                ]
            )
    table("expanded-gates", "gate fit initial active residual optimal n pct", rows)


if __name__ == "__main__":
    run()
