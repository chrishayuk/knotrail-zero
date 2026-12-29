#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p work/ii/site
cp championship2/web/{zero-iii.mjs,discovery.html} results/championship2/zero-iii.wasm work/ii/site/
cp results/discover/{geometry.csv,inspect.html,witness.txt,placements.csv,guarantees.csv} work/ii/site/
if [[ "${1:-}" != --demo ]]; then
    cp arena/Players/championship2.json work/ii/site/
    cp results/championship2/{README.md,protocol.md,*.csv,*.txt} work/ii/site/
    (cd work/ii/site && shasum -a 256 *.html *.mjs *.wasm *.txt *.json *.csv *.md >SHA256SUMS)
fi
