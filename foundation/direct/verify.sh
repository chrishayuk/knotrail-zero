#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
B=foundation/direct
python3 $B/verify.py
python3 $B/demo.py
python3 - <<'PY'
import json
from pathlib import Path
p=Path('foundation/direct/Direct.ipynb')
env={}
for cell in json.loads(p.read_text())['cells']:
 if cell['cell_type']=='code':exec(''.join(cell['source']),env)
PY
mkdir -p work/direct
clang++ -O3 -std=c++17 "$B/check.cpp" -o work/direct/check
work/direct/check
git diff --exit-code -- "$B"
