"""Independently regenerate the nominated history zero tape, trees and live pin."""

from distil import *
from students import fallback
import tempfile


def replay_fit():
    chosen = read(O / "selection.json")["arm"]
    assert chosen == "ten"
    record = read(O / "graphs0.gz")[chosen]
    manifest = record["manifest"]
    with tempfile.TemporaryDirectory(dir=H) as tmp:
        stream = generate(0)
        tape = []
        with pipe([H / "search"]) as ask:
            for i in range(manifest["n"]):
                p, a, opts = next(stream)
                scores = ask("10 0 " + p)[:7]
                tape.append(p + " " + " ".join(scores) + "\n")
        stream.close()
        data = "".join(tape).encode()
        assert hashlib.sha256(data).hexdigest() == manifest["labels"]
        trees = subprocess.check_output(
            [U / "train", str(len(tape)), "3", "220", "6", "1", "0"], input=data
        )
        assert hashlib.sha256(trees).hexdigest() == manifest["trees"]
        payload = dict(
            tables=fallback(),
            plan=plan(0, "old"),
            models={"old": trees.decode()},
            manifest=digest(manifest),
            sources=manifest["groups"]
            + [manifest["generation"], digest(manifest), manifest["labels"]],
            checks=[],
        )
        db = Path(tmp) / "new"
        pin = subprocess.check_output(
            [BIN, "install", db], input=json.dumps(payload), text=True
        ).strip()
        assert pin == record["pin"]
        with player(db, pin) as (act, _, _):
            z = read(O / "hold.gz")
            with player(V / "museum", (V / "pin").read_text()) as (ref, _, _):
                assert games(z["roots"], act, ref) == z["games"][0]["versus"]
        print("Confirmed", pin)


if __name__ == "__main__":
    replay_fit()
