set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
p=foundation/abstract
python3 "$p/ceiling.py" --fresh
python3 "$p/induce.py"
python3 "$p/validate.py"
python3 "$p/referee.py"
python3 "$p/analysis_roles.py"
python3 "$p/cases.py"
python3 "$p/demo.py"
python3 - <<'PY'
import json
ns={}
for cell in json.load(open("foundation/abstract/Abstract.ipynb"))["cells"]:
    if cell["cell_type"]=="code":exec("".join(cell["source"]),ns)
PY
