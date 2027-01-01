"""Exploratory teacher diagnostic. This never enters nomination or fitting."""

from strong import *
import inspect


def label_probe():
    z = read(R / "labels.gz")
    # Filter on the opening origin, phase and available moves only.
    out = []
    with pipe([H / "guide"]) as ask, player(V / "museum", (V / "pin").read_text()) as (
        old,
        _,
        _,
    ):
        for i, (p, *_) in enumerate(z):
            line = unpack(p)
            if not (8 <= len(line) <= 19 and group(line[:6]) % 2):
                continue
            m = mask(line.encode())
            if m < 0 or m & 128 or m.bit_count() < 2:
                continue
            opts = [j for j in range(7) if m >> j & 1]
            record = [line, old(line, None), opts]
            row = [i]
            for fn in [guided, scaled]:
                trace = []

                def caller(s):
                    reply = ask(s)
                    trace.append(int(reply[0]))
                    return reply

                scores = fn(caller, record, Counter())
                row.append([trace[0], scores])
            out.append(row)
    write(O / "signals.gz", out)
    print("soft targets", len(out))


if __name__ == "__main__":
    script = (
        inspect.getsource(guided)
        .replace("def guided(", "def scaled(")
        .replace("query(256,", "query(4096,")
        .replace("query(512,", "query(4096,")
        .replace("< 48", "< 768")
    )
    assert script.count("query(4096,") == 2 and "< 768" in script
    exec(script)
    label_probe()
