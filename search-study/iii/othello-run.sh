#!/bin/bash
set -eu
bash search-study/iii/transfer.sh
python3 search-study/iii/port.py
work/iii/port/play fit
work/iii/port/play matches
python3 search-study/iii/reversi_audit.py
