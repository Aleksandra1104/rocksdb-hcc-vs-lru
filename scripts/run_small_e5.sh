#!/bin/bash
# E5 (0.5 GB database): does LRUCache's hit-rate advantage come from its
# high-priority pool? Same setting as E4 at skew 10 (64 MB cache), with the
# LRU high-priority pool ratio at 0 (plain LRU: no pool, no promotion of
# blocks that were hit before), 0.5 (the default used so far) and 0.9.
# HyperClockCache is rerun as the reference (it ignores the ratio).
cd "$(dirname "$0")"; source small_env.sh
for T in 1 14; do
  # disk-bound, as in E4: 200,000 lookups at 1 thread, 100,000 per thread at 14
  if [ $T -eq 1 ]; then READS=200000; else READS=100000; fi
  for HP in 0 0.5 0.9; do
    python3 bench.py --exp E5 --num $NUM --cache lru_cache --shard-bits 6 --cache-mb 64 \
      --hipri $HP --threads $T --reads $READS --skew 10 --reps 3 --results results_e5_small.csv || exit 1
  done
  python3 bench.py --exp E5 --num $NUM --cache auto_hyper_clock_cache --shard-bits 1 --cache-mb 64 \
    --threads $T --reads $READS --skew 10 --reps 3 --results results_e5_small.csv || exit 1
done
echo "E5 (small) finished: $(date)"
