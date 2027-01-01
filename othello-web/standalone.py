"""Package the engine check and its module worker without requiring HTTP."""

import base64
import json
from pathlib import Path

here = Path(__file__).resolve().parent
v = here / "v1"


def script(name):
    return "\n".join(
        s.removeprefix("export ")
        for s in (v / name).read_text().splitlines()
        if not s.startswith("import ")
    )


adapter = script("othello.js")
worker = (
    adapter
    + "\n"
    + script("worker.js").replace("createEngine()", "createEngine(binary)")
)
insert = f"""
{adapter}
{script("verify.js")}
const encoded='{base64.b64encode((v / "othello.wasm").read_bytes()).decode()}'
const binary=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))
const body='const binary=Uint8Array.from(atob("'+encoded+'"),c=>c.charCodeAt(0));'+{json.dumps(worker)}
"""
page = (
    script("index.html")
    .replace('<script type="module">', '<script type="module">' + insert)
    .replace("await createEngine()", "await createEngine(binary)")
    .replace(
        "new URL('./worker.js',import.meta.url)",
        "URL.createObjectURL(new Blob([body],{type:'text/javascript'}))",
    )
    .replace(
        "await (await fetch('./data/checks.json')).json()",
        (v / "data/checks.json").read_text().strip(),
    )
    .replace("export ", "")
    .replace(",{type:'module'}", "")
    .replace("import.meta.url", "location.href")
    .replace("./exhibits/", "./v1/exhibits/")
)
(here / "standalone.html").write_text(page + "\n")
