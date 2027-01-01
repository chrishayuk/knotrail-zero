from lab4 import *


def route(model, threshold):
    def decide(line, s):
        scores = model.score(line)
        best = max([3, 2, 4, 1, 5, 0, 6], key=scores.__getitem__)
        if threshold:
            a = base(s)
            if scores[best] - scores[a] <= threshold:
                return a
        return best

    return decide


if __name__ == "__main__":
    dev = read(R / "dev.gz")
    for h in range(6):
        path = R / f"practice{h}.gz"
        spec = (U / f"d{h}").read_text()
        assert len(spec.splitlines()) == 221
        trials = {}
        for k in [0, 1]:
            model = [Model, Guarded][k](spec)
            for threshold in [0, 5000, 15000] if k else [0]:
                trials[f"{k}-{threshold}"] = games(dev, route(model, threshold))
        print(h, {a: round(mean(points(z)), 3) for a, z in trials.items()}, flush=True)
        save(path, trials)
