set -eu
src=search-study/acquire/graph/main.rs
dep=target/release/deps
set -- "$dep"/libknotrail-*.rlib
test "$#" = 1
rustc --edition 2021 -O -C codegen-units=1 "$src" -L "$dep" --extern knotrail="$1" -o work/acquire/graph
