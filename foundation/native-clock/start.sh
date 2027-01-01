#!/bin/bash
# Transient macOS job. No KeepAlive, interval, login installation or auto-restart.
set -eu
case "${1:-}" in 0|1) ;; *) exit 2 ;; esac
cd work/long
test ! -e PAUSE
python3 clock.py status
python3 - "$1" <<'PY'
import os,sys,plistlib
from pathlib import Path
shard=sys.argv[1]
root=Path.cwd()
plist=dict(Label="org.knotrail.zero.nativeclock."+shard,
    ProgramArguments=[sys.executable,"guard.py",sys.executable,"clock.py",shard],
    WorkingDirectory=str(root),RunAtLoad=True,KeepAlive=False,
    StandardOutPath=str(root/(shard+".log")),StandardErrorPath=str(root/(shard+".err")))
(root/(shard+".plist")).write_bytes(plistlib.dumps(plist))
PY
launchctl bootstrap "gui/$(id -u)" "$PWD/$1.plist"
