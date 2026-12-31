#!/bin/bash
# Private recovery on this machine. Never put the worker or databases in Git.
set -euo pipefail
bash foundation/night/backup.sh
root="$PWD/work/night/recovery/$(git rev-parse HEAD)"
cp -n "${LEARN_AUTHORITY:-/private/tmp/learn-authority-v1}" "$root/authority"
test "$(shasum -a 256 "$root/authority" | cut -d' ' -f1)" = d213afee47a18207d04ab8df064e3ccf6cebf0a49acf5b4c36255ba2fbfee37b
cp -n "${INVEST_WORKER:-/private/tmp/learn060-worker-v1}" "$root/discriminate"
test "$(shasum -a 256 "$root/discriminate" | cut -d' ' -f1)" = 485d95986be42ffbebd481a08d175215c349d1fbb5adfda82807e47589e393be
test -f "$root/investigate.zip" || zip -q "$root/investigate.zip" work/investigate/*.core.gz work/observe/*.core.gz work/observe/native/*.rs work/observe/partition/*.rs work/observe/cross/*.rs work/ancestry/native/*.rs work/ancestry/excluded.gz
(cd "$root"
 shasum -a 256 investigate.zip authority discriminate > INVESTIGATE.sha256
 shasum -a 256 -c INVESTIGATE.sha256
 unzip -tq investigate.zip
 repo=$(mktemp -d "$root/replay.XXXXXX")
 git -C test.git archive HEAD foundation search-study/othello-replay neural | tar -xf - -C "$repo"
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
 git --git-dir="$root/test.git" archive HEAD "$D" | tar -xf - -C original
 diff -r -x __pycache__ "original/$D" "$D"
 echo "Recovered and replayed $root"
)
