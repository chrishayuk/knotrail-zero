#!/bin/bash
set -euo pipefail
p=foundation/rc2
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for h in 0 1 2 3 4 5; do
 for i in {1..180};do
  test -e "$p/results/c-lines$h-2.gz" && break
  sleep 2
 done
 test -e "$p/results/c-lines$h-2.gz"
 test ! -e "$p/results/c-fit$h.gz" || continue
 PYTHONPATH="$p" python3 -c 'from train import *; h=int(sys.argv[2]); start=time.process_time();train_c(h);print("cpu",h,time.process_time()-start,"rss",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)' c "$h"
done
