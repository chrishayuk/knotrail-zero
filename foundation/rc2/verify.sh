#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
p=foundation/rc2
for test in results ceiling alternatives audit credit partition read_confirm witness;do
 python3 "$p/$test.py"
done
python3 "$p/credit.py" --repeat
python3 - <<'PY'
import json
from pathlib import Path
p=Path('foundation/rc2')
env={}
for cell in json.loads((p/'Destination.ipynb').read_text())['cells']:
 if cell['cell_type']=='code':exec(''.join(cell['source']),env)
PY
git diff --exit-code -- "$p"
