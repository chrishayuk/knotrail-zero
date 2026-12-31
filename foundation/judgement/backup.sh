#!/bin/bash
# Compatibility command for replay of the original committed experiment.
set -euo pipefail
revision=6a88b71be0f4a860546f967f06091b912164ad47
manifest=JUDGEMENT
source foundation/night/replay-temp.sh
(
 git -C "$source_repo" archive "$revision" foundation search-study/othello-replay neural | tar -xf - -C "$repo"
 cd "$repo"
 unzip -q "$root/inputs.zip"
 unzip -q "$root/judgement.zip"
 unzip -q "$root/evidence.zip" -d work/ancestry
 export LEARN_AUTHORITY="$PWD/work/ancestry/authority"
 chmod u+x "$LEARN_AUTHORITY"
 D=foundation/judgement
 python3 "$D/check_replica.py"
 python3 "$D/show.py"
 python3 - <<'PY'
import nbformat
n=nbformat.read('foundation/judgement/Judgement.ipynb',as_version=4)
nbformat.validate(n)
gl={}
for c in n.cells:
    if c.cell_type=='code':
        exec(c.source,gl)
print("Notebook passed on restored branch")
PY
 mkdir original
 git -C "$source_repo" archive "$revision" "$D" | tar -xf - -C original
 diff -r -x __pycache__ "original/$D" "$D"
 echo "Verified replay of $revision"
)
