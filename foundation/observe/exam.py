from lab import generate, g, out
from foundation.observe.learn import freeze

if __name__ == "__main__":
    assert freeze() == g.load(out / "freeze.json")
    generate("exam")
