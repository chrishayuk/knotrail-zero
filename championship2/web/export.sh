#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/ii/site
cp championship2/web/{zero-iii.mjs,discovery.html} results/championship2/zero-iii.wasm work/ii/site/
cp results/discover/{geometry.csv,inspect.html,witness.txt,placements.csv,guarantees.csv} work/ii/site/
if [[ "${1:-}" != --demo ]]; then
    cp arena/Players/championship2.json work/ii/site/
    cp results/championship2/{README.md,protocol.md,*.csv,*.txt} work/ii/site/
    # Resolve links into the private repository only in the review copy.
    python3 - <<'PY'
from pathlib import Path
from urllib.parse import urljoin
import re
for name in ("README.md",):
    path = Path("work/ii/site") / name
    base = "https://github.com/chrishayuk/knotrail-zero/blob/main/results/championship2/"
    path.write_text(re.sub(r'\]\((\.\./[^)]+)\)',lambda m:"]("+urljoin(base,m[1])+")",path.read_text()))
PY
    cp results/championship2/protocol.sha256 work/ii/site/
    (cd work/ii/site && shasum -a 256 *.html *.mjs *.wasm *.txt *.json *.csv *.md *.sha256 >SHA256SUMS)
    python3 - <<'PY'
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
site = Path("work/ii/site")
files = [s.split(maxsplit=1)[1] for s in (site/"SHA256SUMS").read_text().splitlines()]
with ZipFile("work/ii/Championship-II-review.zip","w",compression=ZIP_DEFLATED) as archive:
    for name in ["SHA256SUMS",*files]:
        archive.write(site/name,name)
PY
fi
