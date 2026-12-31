#!/bin/bash
# In a clean, disposable checkout of this revision, after verifying both local archives.
set -euo pipefail
test ! -e work/ancestry
test ! -e work/othello
test ! -e work/consequences
assets=$(cd "${1:?provide the local recovery directory}" && pwd)
(cd "$assets" && shasum -a 256 -c ANCESTRY.sha256)
unzip -q "$assets/inputs.zip"
unzip -q "$assets/evidence.zip" -d work/ancestry
export LEARN_AUTHORITY="$PWD/work/ancestry/authority"
chmod u+x "$LEARN_AUTHORITY"
(cd work/othello && rustc --edition=2021 -O -C codegen-units=1 main.rs -o zero-othello)
(cd work/consequences/native && rustc --edition=2021 -O -C codegen-units=1 main.rs -o offers)
D=foundation/ancestry
python3 "$D/rebuild.py"
python3 "$D/check_ancestry.py"
for name in calibration matched detail view; do python3 "$D/$name.py"; done
