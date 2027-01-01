"""Fresh qualification, plus the two crossed checks. No model selection."""

from judge_data import g, out
from foundation.judgement.new_fits import generate_roots, sample, histories, freeze
from foundation.judgement.fit import seal
from foundation.judgement.evaluate import batch, fields, summary


def exams(repeat):
    name = "test" if repeat else "exam"
    return g.load(out / f"{name}0.gz") + g.load(out / f"{name}1.gz")


def cross(repeat, refit):
    assert repeat or refit
    test = exams(repeat)
    ids = histories if refit else range(6)
    data = dict(
        roots=g.digest(test),
        models=freeze() if refit else seal(),
        fields=fields,
        wins=sum(s[0][1] == 1 for _, pairs in test for pair in pairs for s in pair),
        grid=[],
    )
    for h in ids:
        data["grid"].append(
            [batch(test[k : k + 16], h, (25,)) for k in range(0, len(test), 16)]
        )
    return data


checks = [
    ("replica", True, True),
    ("new_openings", True, False),
    ("new_histories", False, True),
]

if __name__ == "__main__":
    assert freeze() == g.load(out / "frozen.json") and seal() == g.load(
        out / "seal.json"
    )
    for name, roots in generate_roots():
        if name.startswith("test"):
            sample(name, roots)
            print(name, flush=True)
        else:
            assert [r for r, _ in g.load(out / f"{name}.gz")] == roots
    for name, repeat, refit in checks:
        data = cross(repeat, refit)
        g.write(out / (name + ".gz"), data)
        result = summary(data)
        g.write(out / (name + ".json"), result)
        print(name, result["full-25"]["cross/rank"]["over_random"]["batch"], flush=True)
