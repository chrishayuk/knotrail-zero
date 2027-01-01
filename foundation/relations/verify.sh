set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
p=foundation/relations
python3 "$p/scope.py"
python3 "$p/mine.py"
python3 "$p/replay.py"
python3 "$p/shift.py"
python3 "$p/validate.py"
python3 "$p/union.py"
python3 "$p/measure.py"
python3 "$p/demo.py"
python3 - <<'PY'
import json
ns={}
for cell in json.load(open("foundation/relations/Relations.ipynb"))["cells"]:
    if cell["cell_type"]=="code":exec("".join(cell["source"]),ns)
PY
