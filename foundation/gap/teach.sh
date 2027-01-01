set -eu
e=foundation/gap
v=work/gap
mkdir -p "$v"
clang++ -O3 -std=c++17 "$e/teach.cpp" -o "$v/teach"
for i in 0 1 2 3 4 5;do
 test ! -f "$v/STOP"
 if ! test -s "$v/t$i"; then
 "$v/teach" $((998100+i)) > "$v/t$i.tmp" 2>"$v/t$i.log"
 test "$(wc -l < "$v/t$i.tmp")" -eq 24576
 mv "$v/t$i.tmp" "$v/t$i"
 fi
done
