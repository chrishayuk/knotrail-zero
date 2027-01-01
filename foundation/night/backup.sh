#!/bin/bash
# Compatibility entry point for milestone checks. Does not write archives.
set -euo pipefail
git rev-parse --verify HEAD
for tag in zero-championship-v1 zero-championship-v2; do
  git rev-parse --verify "refs/tags/$tag^{commit}"
done
git fsck --connectivity-only --no-dangling
if [[ -f work/f2/consumer/nominate/src/lib.rs ]]; then
  printf '%s  %s\n' 824b451cfaa7c8fe62428af56338e58548f83bfd779570bff73709cb3f6c3ca9 work/f2/consumer/nominate/src/lib.rs | shasum -a 256 -c -
fi
