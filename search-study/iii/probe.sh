#!/bin/bash
set -eu
python3 search-study/iii/port.py
work/iii/port/play sample > work/iii/othello.obs
work/iii/port/play ties > work/iii/ties.csv
python3 search-study/iii/probe.py
python3 search-study/iii/rotate.py
