#!/bin/bash
# Rounds of solver lessons, now on the deep boards: those of games against a defender who resists as long as possible.
# A round is kept if that defender is given the win back in fewer games, and the random one in at most 0.6%.
# Earlier: A round is kept if a defender who replies at random is given the win back less often, through Zero's move 9.
# The number of wrong boards alone misleads: mending an early board opens all the boards under it.
cd "$(dirname "$0")/../.."; W=work/perfect; best=$W/c4.mind; least=21.23; files="$W/r0.txt $W/r1.txt $W/r2.txt $W/r3.txt $W/r4.txt $W/r5.txt"
export RATE=0.3 CAUTION=10  # smaller steps: with the usual ones, new patterns did not carry over to boards held back
for k in 6 7 8 9 10 11; do
  python3 $W/deep.py $best 12000 $((100+k)) $W/d$k.txt | cut -c1-160; files="$files $W/d$k.txt"
  target/release/examples/perfect teach $best $W/c$k.mind 120 12 15 $k $files $W/anchors.txt | sed -n '1p;$p'
  printf '#!/bin/sh\nexec target/release/examples/zero play connect-four %s\n' $W/c$k.mind > work/arena/deep-perfect-c$k; chmod +x work/arena/deep-perfect-c$k
  python3 $W/deep.py $W/c$k.mind 3000 > $W/g$k.log &
  python3 $W/exam.py $W/c$k.mind > $W/e$k.log &
  for s in 1 2; do nice python3 foundation/arena/play.py perfect-c$k-$s deep-perfect-c$k arena 0 128 1 751$s 2>&1 | tail -1 > $W/a$k-$s.log & done
  wait
  easy=$(grep random $W/g$k.log | grep -o '([0-9.]*' | tr -d '('); hard=$(grep stubborn $W/g$k.log | grep -o '([0-9.]*' | tr -d '(')
  echo "round $k: stubborn defender $hard% (best so far $least%), random defender $easy%. $(grep -o 'on [0-9.]*%' $W/e$k.log | head -1) of unseen boards. ARENA $(cat $W/a$k-*.log | awk '{print $7}' | tr '\n' ' ')"
  if [ "$(echo "$hard < $least && $easy <= 0.6" | bc)" = 1 ]; then least=$hard; best=$W/c$k.mind; echo "  kept"; else echo "  not kept"; fi
done
echo "DONE best $best with $least"
