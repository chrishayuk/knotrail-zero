set -eu
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
export PYTHONDONTWRITEBYTECODE=1
p=foundation/quiet
for name in scope check summary trace retarget demo; do
  python3 "$p/$name.py"
done
python3 - <<'PY'
import json
ns={}
for cell in json.load(open("foundation/quiet/Quiet.ipynb"))["cells"]:
    if cell["cell_type"]=="code":exec("".join(cell["source"]),ns)
PY
