#!/bin/bash
# Compatibility command for replay of the original committed experiment.
set -euo pipefail
revision=02f6ff400e9a1b6f4b6e5f7b5e235a5cc8c84561
manifest=OBSERVE
source foundation/night/replay-temp.sh
(
 git -C "$source_repo" archive "$revision" foundation search-study/othello-replay neural | tar -xf - -C "$repo"
 cd "$repo"
 unzip -q "$root/observe.zip"
 export LEARN_AUTHORITY="$root/authority"
 D=foundation/observe
 python3 "$D/audit.py"
 python3 "$D/examples.py"
 python3 "$D/view.py"
 python3 foundation/native-clock/replay.py
 python3 - <<'PY'
import nbformat
n=nbformat.read('foundation/observe/Observe.ipynb',as_version=4)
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
