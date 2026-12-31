set -eu
p=foundation/tactics
w=work/tactics
mkdir -p "$w"
clang++ -std=c++17 -O3 "$p/extract.cpp" -o "$w/extract"
clang++ -std=c++17 -O3 -shared -fPIC "$p/static.cpp" -o "$w/static.lib"
python3 "$p/build.py"
