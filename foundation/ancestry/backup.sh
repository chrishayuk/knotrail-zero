#!/bin/bash
# Compatibility command for replay of the original committed experiment.
set -euo pipefail
revision=6cc63cadd840c8a64e327a447c706b81e026bd94
manifest=ANCESTRY
source foundation/night/replay-temp.sh
(
 git -C "$source_repo" archive "$revision" | tar -xf - -C "$repo"
 assets=$root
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
 git -C "$source_repo" archive "$revision" foundation/ancestry | tar -xf - -C "$repo/original"
 diff -r -x __pycache__ original/foundation/ancestry foundation/ancestry
 echo 'Recovered and replayed' "$repo"
)
