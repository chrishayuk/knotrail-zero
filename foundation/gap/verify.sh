set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
python3 foundation/gap/audit.py
python3 foundation/gap/viewer.py
python3 - <<'PY'
import json
with open('foundation/gap/Gap.ipynb') as f:
    notebook = json.load(f)
scope = {}
for cell in notebook['cells']:
    if cell['cell_type'] == 'code':
        exec(''.join(cell['source']), scope)
PY
