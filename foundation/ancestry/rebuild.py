"""Rebuild the pinned generator from the separate local recovery inputs."""

from origins import g, lab, teach, out, fetch

if __name__ == "__main__":
    g.out = lab
    exe = lab / "native/branches"
    g.stage((teach.programs(), list(range(18))), exe)
    assert g.load(lab / "pin.json") == g.load(out / "pin.json")
    for name in ("h0b0", "q0", "x0", "x1"):
        root, pairs = fetch(name)[0]
        assert g.digest(g.query(root, range(12), binary=exe)) == g.digest(pairs)
    print("Native branch reconstruction passed")
