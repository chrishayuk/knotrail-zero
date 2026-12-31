#!/bin/bash
# Complete research branch and two championships, plus private local evidence.
set -euo pipefail
bash foundation/night/backup.sh
root="$PWD/work/night/recovery/$(git rev-parse HEAD)"
orig="$PWD/work/night/recovery/6cc63cadd840c8a64e327a447c706b81e026bd94"
(cd "$orig" && shasum -a 256 -c ANCESTRY.sha256)
cp -n "$orig/evidence.zip" "$orig/inputs.zip" "$root/"
test -f "$root/judgement.zip" || zip -q "$root/judgement.zip" work/judgement/*.core.gz
(cd "$root"
 shasum -a 256 inputs.zip evidence.zip judgement.zip > JUDGEMENT.sha256
 shasum -a 256 -c JUDGEMENT.sha256
 unzip -tq judgement.zip
 repo=$(mktemp -d "$root/test.XXXXXX")
 git -C test.git archive HEAD foundation search-study/othello-replay neural | tar -xf - -C "$repo"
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
 git --git-dir="$root/test.git" archive HEAD "$D" | tar -xf - -C original
 diff -r -x __pycache__ "original/$D" "$D"
 echo "Recovered and replayed $root"
)
