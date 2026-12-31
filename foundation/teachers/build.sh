set -eu
t=foundation/teachers
w=work/teachers
mkdir -p "$w" "$t/results"
python3 "$t/make.py"
cargo build -j1 --release --locked --offline --manifest-path foundation/cup/Cargo.toml --target-dir championship2/target --bin cup-c4
d=championship2/target/release/deps
rustc --edition=2021 -O "$t/guide.rs" -L dependency="$d" --extern zero_iii="$d/libzero_iii.rlib" -o "$w/guide"
clang++ -O3 -std=c++17 -shared -fPIC "$t/mask.cpp" -o "$w/mask.lib"
