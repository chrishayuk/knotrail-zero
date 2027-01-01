#!/bin/bash
# Compatibility command for replay of the original committed experiment.
set -euo pipefail
revision=e812ffc6121403bf9211ca0cfdabbff9488ddccf
manifest=INVESTIGATE
source foundation/night/replay-temp.sh
(
 git -C "$source_repo" archive "$revision" foundation search-study/othello-replay neural | tar -xf - -C "$repo"
 cd "$repo"
 unzip -q "$root/investigate.zip"
 export LEARN_AUTHORITY="$root/authority"
 export INVEST_WORKER="$root/discriminate"
 D=foundation/investigate
 python3 "$D/check.py" --full
 python3 foundation/native-clock/replay.py
 python3 - <<'PY'
import nbformat
n=nbformat.read('foundation/investigate/Second.ipynb',as_version=4)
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
