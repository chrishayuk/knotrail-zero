#!/bin/bash
set -eu
study=search-study/iii
python3 "$study/port.py"
if [ ! -f "$study/records/transfer/s1024/confirmation.csv" ]; then
    work/iii/port/play confirm 1024
fi
python3 "$study/confirm.py"
work/iii/port/play sample replicate >work/iii/confirm.obs
python3 "$study/probe.py" replicate
