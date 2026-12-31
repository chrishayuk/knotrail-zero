"""Post-hoc. Test explicit counterexamples against earlier actual policies."""

from compete import *
from check import legal, win
import base as lab
import bindings as prior
from play import choose_step, recognise, index_program, follow


def run():
    roots = lab.get("roots")
    results = {}
    with player(V / "museum", basepin()) as (f, _, e):
        s = Forest(e["models"]["old"])
        for h in range(6):
            prog = lab.earlier(f"joined{h}")
            m = prior.Matcher(prog)
            g = getq(f"compiled{h}")
            index = index_program(g)
            for i, (hs, fail, n) in lab.get("versus").items():
                if not fail or fail == "?":
                    continue
                p = roots[int(i)]
                assert fail.startswith(p)
                assert all(
                    x in legal(fail[:j]) and (not j or not win(fail[:j]))
                    for j, x in enumerate(fail)
                )
                assert (win(fail) and (len(fail) - len(p)) % 2 == 0) or len(fail) == 42
                values = []
                for arm in ["frozen", "prior", "quiet"]:
                    t = None
                    for j in range(len(p), len(fail), 2):
                        q = fail[:j]
                        a = f(q, None)
                        z = s.scores(q)
                        flags = mask(q.encode())
                        if arm == "prior":
                            a, t = (
                                prior.decide(m(q)[0], a, z, flags)
                                if t is None
                                else prior.continue_plan(t, int(q[-1]))
                            )
                        elif arm == "quiet":
                            a, t = (
                                choose_step(
                                    g, recognise(index, q), a, z, flags, "combined"
                                )
                                if t is None
                                else follow(g, t, int(q[-1]))
                            )
                        if str(a) != fail[j]:
                            break
                    else:
                        values.append(True)
                        continue
                    values.append(False)
                assert values[0]
                results.setdefault(i, []).append(values)
    lab.save("older", results)
    for i, rows in results.items():
        print(i, list(map(sum, zip(*rows))))


if __name__ == "__main__":
    run()
