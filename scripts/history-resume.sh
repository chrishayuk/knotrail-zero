#!/bin/bash
# After history-benchmark.sh, exercise recovery of all three nonempty
# WALs in disposable copies, and finish the interrupted benchmark.
set -euo pipefail
cd "$1"
restored=$PWD
cd benchmark/zero
mkdir work/recovery-test
setup=(--game connect-four --games 2000 --policy --sims 300 --threads "${THREADS:-6}")
for pair in c4-stored-2:2 c4-stored-3:3 full-loop-again:1; do
    from=${pair%:*}
    seed=${pair#*:}
    dest="work/recovery-test/$from"
    mkdir "$dest"
    cp "$restored"/work/"$from"/learning.knotrail* "$dest/"
    test -s "$dest/learning.knotrail-wal"
    target/release/zero export "${setup[@]}" --seed "$seed" --out "$dest" --to "$dest/text"
    log="$restored/work/$from.log"
    if [[ $seed == 1 ]]; then log="$restored/work/$from/run.log"; fi
    # gen-0 is the starting policy. A logged update can be partway
    # through a generation when the writer stops.
    n=$(($(find "$dest/text" -name 'gen-*.model' | wc -l) - 1))
    for ((i=0;i<=n;i++)); do test -f "$dest/text/gen-$i.model"; done
    cmp "$dest/text/gen-$n.model" "$dest/text/final.model"
    echo "$from logged $(grep -c '^generation ' "$log") last complete $n"
    test "$n" -gt 0
    shasum -a 256 "$dest/text/final.model"
done
sums=$PWD/bench/full-loop/SHA256SUMS
(cd "$dest/text" && head -n "$n" "$sums" | shasum -a 256 -c -)
target/release/zero learn "${setup[@]}" --seed 1 --generations 30 --out "$dest" | tee "$dest/learning.log" | grep -E 'opened in|^generation |^done'
target/release/zero export "${setup[@]}" --seed 1 --out "$dest" --to "$dest/complete"
(cd "$dest/complete" && shasum -a 256 -c "$sums")
# Reproducing the exact Knotrail revision also checks publication order.
cmp <(grep '^done:' "$restored/work/c4-stored-1.log") <(grep '^done:' "$dest/learning.log")
