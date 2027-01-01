set -eu
B=foundation/direct
U=work/direct
for args in '2048 2 100 5 1 0' '8192 2 140 6 1 0' '8192 0 100 5 1 0' '8192 2 140 1 1 0' '8192 2 140 6 1 1' '24576 2 220 6 1 0' '8192 0 140 6 1 0' '8192 1 140 6 1 0' '2048 2 140 6 1 0';do
 set -- $args
 name=p$1-$2-$4-$6
 if ! test -s "$U/$name"; then
  test "$(wc -l < "$U/fit0.txt")" -ge "$1"
  "$U/train" "$@" < "$U/fit0.txt" > "$U/tmp" 2>>"$U/cost"
  mv "$U/tmp" "$U/$name"
 fi
 python3 "$B/lab4.py" c "$name"
done
