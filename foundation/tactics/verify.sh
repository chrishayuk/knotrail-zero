set -eu
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
python3 foundation/tactics/check_cert.py
python3 foundation/tactics/demo.py
python3 - <<'PY'
import json
ns={}
for c in json.load(open("foundation/tactics/Tactical.ipynb"))["cells"]:
    if c["cell_type"]=="code":exec(''.join(c['source']),ns)
PY
