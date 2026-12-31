#!/bin/bash
set -eu
dir=work/long
test ! -e "$dir/inputs.sha256"
mkdir -p "$dir/work/iii"
cp foundation/native-clock/{clock.py,PROTOCOL.md} search-study/iii/guard.py "$dir/"
cp championship2/target/release/cup-c4 "$dir/"
cp work/cup/check/work/iii/external{,.bin} "$dir/work/iii/"
cp work/cup/audit "$dir/"
cp target/debug/examples/foundation "$dir/qualify"
python3 - <<'PY'
from pathlib import Path
import json,gzip
with gzip.open("foundation/cup/results/c.jsonl.gz","rt") as f:
    roots=json.loads(next(f))["roots"]
Path("work/long/starts.txt").write_text("".join(s+"\n" for s in roots))
PY
cd "$dir"
shasum -a 256 starts.txt clock.py guard.py PROTOCOL.md cup-c4 qualify audit work/iii/external{,.bin} >inputs.sha256
