set -eu
B=foundation/direct
U=work/direct
mkdir -p $U
for exe in teach train;do
 clang++ -std=c++17 -O3 "$B/$exe.cpp" -o "$U/$exe"
done
clang++ -std=c++17 -O3 -shared -fPIC "$B/play.cpp" -o "$U/player.lib"
