set -eu
cd work/twin/edax-reversi-4.6/src
# Darwin requires size to be a multiple of alignment, as in Edax eval.c.
sed -i '' 's/aligned_alloc(32, (size + HASH_N_WAY + 1) \* sizeof (Hash))/aligned_alloc(32, adjust_size(32, (size + HASH_N_WAY + 1) * sizeof (Hash)))/' hash.c
grep 'aligned_alloc(32, adjust_size' hash.c
make build ARCH=armv8-a COMP=clang CC=clang OS=osx
