#!/bin/bash
set -euo pipefail
bash foundation/night/backup.sh
dir="work/night/recovery/$(git rev-parse HEAD)"
cp -n work/ancestry/evidence.zip "$dir/"
test -f "$dir/inputs.zip" || zip -q "$dir/inputs.zip" work/othello/*.rs work/consequences/native/*.rs work/ancestry/excluded.gz
(cd "$dir"
 shasum -a 256 evidence.zip inputs.zip > ANCESTRY.sha256
 for f in evidence.zip inputs.zip; do unzip -tq "$f"; done
 repo=$(mktemp -d "$PWD/replay.XXXXXX")
 git -C test.git archive HEAD | tar -xf - -C "$repo"
 assets=$PWD
 cd "$repo"
 bash foundation/ancestry/restore.sh "$assets"
 python3 - <<'PY'
import nbformat
n=nbformat.read('foundation/ancestry/Ancestry.ipynb',as_version=4)
nbformat.validate(n)
gl={}
for c in n.cells:
    if c.cell_type=='code':
        exec(c.source,gl)
print("Notebook passed on restored branch")
PY
 mkdir "$repo/original"
 git --git-dir="$assets/test.git" archive HEAD foundation/ancestry | tar -xf - -C "$repo/original"
 diff -r -x __pycache__ original/foundation/ancestry foundation/ancestry
 echo 'Recovered and replayed' "$repo"
)
