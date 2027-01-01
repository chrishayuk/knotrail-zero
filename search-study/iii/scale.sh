#!/bin/bash
set -eu
python3 search-study/iii/port.py
for n in 256 1024; do
  date -u
  work/iii/port/play fit "$n"
  work/iii/port/play matches "$n"
  python3 search-study/iii/reversi_audit.py "$n"
done
