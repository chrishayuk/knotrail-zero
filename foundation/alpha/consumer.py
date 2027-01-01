"""Only rehearsal permissions are granted to historical imports."""

from pathlib import Path
import hashlib
import json
import subprocess

exe = Path("target/debug/zero-foundation-alpha")


def call(op, db, *args, data=None):
    return json.loads(
        subprocess.check_output([exe, op, db, *args], input=json.dumps(data), text=True)
    )


def digest(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def item(
    definition,
    scope,
    *,
    parents=(),
    origins=(),
    checks=(),
    complete=False,
    execute=True,
    promote=False
):
    return dict(
        definition=definition,
        scope=scope,
        parents=list(parents),
        origins=list(origins),
        checks=list(checks),
        complete=complete,
        execute=execute,
        promote=promote,
        promoted=[],
        reason="archived research replay only",
    )


def reopen(db, items):
    warm = call("import", db, data=items)
    cold = call("read", db)
    assert cold == warm
    for x, y in zip(cold["rows"], items, strict=True):
        assert all(x[k] == y[k] for k in ("scope", "definition", "execute", "promote"))
    return cold


def use(row, scope, right="execute"):
    if row["scope"] != scope or not row[right]:
        raise PermissionError(scope)
    return row["definition"]


def save(name, result):
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    path = Path("work") / (name + ".json")
    path.write_text(text)
    frozen = Path(__file__).with_name("results") / path.name
    if frozen.exists():
        assert frozen.read_text() == text, name
    print(name, digest(result), flush=True)
