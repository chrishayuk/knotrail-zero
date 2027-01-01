set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
t=foundation/teachers
python3 "$t/report.py"
python3 "$t/capacity.py"
python3 "$t/paths.py"
python3 - <<'PY'
import json
ns={}
for cell in json.load(open('foundation/teachers/Teacher.ipynb'))['cells']:
    if cell['cell_type']=='code':exec(''.join(cell['source']),ns)
PY
python3 "$t/diagnose.py"
python3 "$t/witness.py"
