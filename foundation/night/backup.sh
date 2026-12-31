#!/bin/bash
set -euo pipefail
test "$(git branch --show-current)" = foundation/learn
id=$(git rev-parse HEAD)
dir="work/night/recovery/$id"
mkdir -p "$dir"
if test ! -f "$dir/research.bundle"; then
 git -c pack.threads=1 bundle create "$dir/research.bundle" refs/heads/foundation/learn refs/tags/zero-championship-v1 refs/tags/zero-championship-v2
fi
git bundle verify "$dir/research.bundle"
test -f "$dir/test.git/HEAD" || git -c pack.threads=1 clone --bare -b foundation/learn "$dir/research.bundle" "$dir/test.git"
test "$id" = "$(git -C "$dir/test.git" rev-parse HEAD)"
for tag in zero-championship-v1 zero-championship-v2; do
 test "$(git rev-parse "$tag")" = "$(git -C "$dir/test.git" rev-parse "$tag")"
done
git -C "$dir/test.git" fsck --full --no-dangling
cp work/f2/consumer/nominate/src/lib.rs "$dir/learn-experiment.rs"
test "$(shasum -a 256 "$dir/learn-experiment.rs" | cut -d' ' -f1)" = 824b451cfaa7c8fe62428af56338e58548f83bfd779570bff73709cb3f6c3ca9
(cd "$dir" && shasum -a 256 research.bundle learn-experiment.rs > SHA256SUMS && shasum -a 256 -c SHA256SUMS)
echo "Verified $id"
