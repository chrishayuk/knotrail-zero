# Call from repository root with the same Knotrail release build.
set -eu
s=search-study/acquire
dep=target/release/deps
set -- "$dep"/libknotrail-*.rlib
test "$#" = 1
clippy-driver --edition=2021 --emit metadata "$s"/graph/main.rs -D warnings -L "$dep" --extern knotrail="$1" -o work/acquire/check.rmeta
rustfmt --edition 2021 --check "$s"/graph/main.rs
ruff check "$s"
ruff format --check "$s"
bash "$s"/graph/build.sh
python3 "$s"/audit.py
python3 "$s"/whole.py
python3 "$s"/verify_game.py
python3 "$s"/verify_scope.py
python3 "$s"/check_facts.py
python3 "$s"/compare_facts.py
python3 "$s"/recover.py
python3 "$s"/holdout.py
python3 "$s"/explain.py
python3 "$s"/report.py
