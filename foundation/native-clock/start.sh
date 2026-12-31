#!/bin/bash
# One bounded job in the current macOS login session. No automatic restart.
set -eu
case "${1:-}" in 0|1) ;; *) exit 2 ;; esac
cd work/long
python3 clock.py status
name="org.knotrail.zero.nativeclock.$1"
launchctl submit -l "$name" -o "$PWD/$1.log" -e "$PWD/$1.err" -- /bin/bash -c 'cd "$1" && exec "$2" guard.py "$2" clock.py "$3"' bash "$PWD" "$(command -v python3)" "$1"
