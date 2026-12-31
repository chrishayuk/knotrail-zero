set -eu
a=foundation/disagree
j=work/disagree
mkdir -p "$a/results" "$j"
python3 foundation/gap/build.py
sed '/^int main(/,$d' work/gap/grow.cpp > "$j/fit_core.h"
clang++ -std=c++17 -O3 -I"$j" -Iwork/gap -Ifoundation/gap -Ifoundation/direct "$a/fit.cpp" -o "$j/fit"
clang++ -std=c++17 -O3 "$a/trace.cpp" -o "$j/trace"
