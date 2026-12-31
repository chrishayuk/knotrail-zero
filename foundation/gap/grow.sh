set -eu
v=work/gap
for i in 0 1 2 3 4 5;do
  test ! -f "$v/STOP"
  for j in {1..180};do test -s "$v/t$i" && break; sleep 2; done
  for config in 'r 16384 4 880' 'a 4096 4 220' 'b 8192 4 220' 'c 16384 3 220';do
   set -- $config
   out=$v/$1$i
   if ! test -s "$out.log";then
    "$v/grow" "$2" "$3" "$4" 6 $((i+1)) 0 <"$v/t$i" >"$out.tmp" 2>"$out.log"
    mv "$out.tmp" "$out"
   fi
   test "$(wc -l < "$out")" -eq "$(($4+1))"
  done
done
