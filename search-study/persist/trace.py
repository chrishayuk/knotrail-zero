"""One-mark interventions for a recorded board. Does the next inference still fire?"""

import json
from util import save, out, root
from transfer import members, coords
from wider import infer_bits, levels


def main():
    record = json.loads((out / "deepest.json").read_text())
    b = {i: c for i, c in enumerate(record["board"]) if c}
    model = levels()[0]["2048"]["links"]
    seq = infer_bits(b, 20, model)
    edges = {}
    for k in range(2, len(seq)):
        for a in members(seq[k] & ~seq[k - 1]):
            edges[a] = []
            for j in members(seq[k - 1] & ~seq[k - 2]):
                if max(abs(j // 20 - a // 20), abs(j % 20 - a % 20)) != 1:
                    continue
                hit = infer_bits(b, 20, model, seq[k - 1] ^ (1 << j), 1)[-1]
                if not (hit >> a & 1):
                    edges[a].append(j)
    last = next(members(seq[-1] & ~seq[-2]))
    chain = [last]
    while edges.get(chain[-1]):
        chain.append(edges[chain[-1]][0])
    print("trace", len(chain), [coords(1 << j, 20)[0] for j in chain])
    record["edges"] = edges
    record["chain"] = chain
    save("dependencies.json", json.dumps(edges, indent=1) + "\n")
    template = root / "trace.html.in"
    if template.exists():
        html = template.read_text().replace(
            "/*RECORD*/", json.dumps(record, separators=(",", ":"))
        )
        save("../trace.html", html)


if __name__ == "__main__":
    main()
