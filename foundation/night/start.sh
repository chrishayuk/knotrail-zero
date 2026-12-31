#!/bin/bash
set -eu
test "$(git branch --show-current)" = foundation/learn
test ! -f work/night/STOP
python3 - "$@" <<'PY'
from pathlib import Path
import sys,plistlib
root=Path.cwd()
lab=root/"work/night"
lab.mkdir(parents=True,exist_ok=True)
job=dict(Label="org.knotrail.zero.consolidate.20261231",
    ProgramArguments=[sys.executable,"-u","foundation/night/guard.py",*sys.argv[1:]],
    EnvironmentVariables={"PATH":"/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/Library/Frameworks/Python.framework/Versions/3.12/bin"},
    WorkingDirectory=str(root),RunAtLoad=True,KeepAlive=False,
    StandardOutPath=str(lab/"log"), StandardErrorPath=str(lab/"log"))
(lab/"overnight.plist").write_bytes(plistlib.dumps(job))
PY
launchctl bootstrap "gui/$(id -u)" "$PWD/work/night/overnight.plist"
