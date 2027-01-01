"""Optional independent check of paired Student intervals and sign tests."""

import json
from pathlib import Path
from scipy.stats import ttest_1samp, binomtest

p = Path(__file__).with_name("results")
for name in ["archive", "fresh"]:
    data = json.loads((p / f"{name}.json").read_text())
    scores = data["scores"]
    for contrast, parts in data["contrasts"].items():
        measures = {
            "priority interaction": ["P", "A", "B", "C"],
            "weight interaction": ["C", "C-", "P", "P+"],
        }.get(contrast)
        if measures is None:
            measures = next(
                [a, b] for a in scores for b in scores if f"{a}-{b}" == contrast
            )
        diff = [
            sum((-1) ** i * v for i, v in enumerate(vals))
            for vals in zip(*(scores[m] for m in measures), strict=True)
        ]
        for i, (expected, group) in enumerate(
            zip(parts, (diff, diff[:18], diff[18:]), strict=True)
        ):
            check = ttest_1samp(group, 0.0)
            ci = check.confidence_interval()
            assert (
                abs(ci.low - expected["pp"][1]) < 1e-5
                and abs(ci.high - expected["pp"][2]) < 1e-5
            )
            pos = sum(v > 0 for v in group)
            neg = sum(v < 0 for v in group)
            assert abs(binomtest(pos, pos + neg).pvalue - expected["sign_p"]) < 1e-10
            if not i:
                print(
                    name,
                    contrast,
                    expected["pp"],
                    "positive",
                    pos,
                    "negative",
                    neg,
                    "t p",
                    round(check.pvalue, 6),
                    "sign p",
                    round(expected["sign_p"], 6),
                )
