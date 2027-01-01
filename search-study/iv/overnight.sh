#!/bin/bash
# Run from the repository root. Always require a positive wall limit.
set -euo pipefail
if [[ $# != 1 || ! "$1" =~ ^[1-9][0-9]?$ ]]; then
    echo "Usage: bash search-study/iv/overnight.sh HOURS (1 to 99)" >&2
    exit 2
fi
s=search-study/iv
root=work/iv/native-championship
shasum -a 256 -c "$s/results/clock-inputs.sha256"
if test -f "$root/inputs.txt"
then
    python3 "$s/audit_clock.py" "$root"
fi
python3 search-study/iii/guard.py python3 "$s/clock.py" --hours "$1"
python3 "$s/audit_clock.py" "$root"
