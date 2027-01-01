set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
a=foundation/disagree
python3 "$a/exclude.py"
python3 "$a/audit8.py"
python3 "$a/clean.py"
python3 "$a/tactical.py"
python3 "$a/continuation.py"
python3 "$a/inspect_demo.py"
python3 - <<'PY'
import json
ns={}
for cell in json.load(open("foundation/disagree/Disagreement.ipynb"))["cells"]:
    if cell["cell_type"]=="code":exec("".join(cell["source"]),ns)
PY
