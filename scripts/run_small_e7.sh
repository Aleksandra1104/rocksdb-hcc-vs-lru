#!/bin/bash
# E7 (0.5 GB database): scan resistance. While the reader threads do skewed
# lookups (skew 10), one extra thread scans the whole database from start to
# end, over and over (db_bench readwhilescanning). Every scanned block passes
# through the cache once, which can push the hot blocks out.
# Each setting runs twice: without the scan (readrandom) and with it, so the
# slowdown caused by the scan can be measured for each cache.
# Rounds are time-based (DURATION seconds), because db_bench's scan thread
# would otherwise stop after --reads steps, long before the readers finish.
cd "$(dirname "$0")"; source small_env.sh
DURATION=${DURATION:-20}
for T in 1 14; do
  for MB in 64 128 256; do
    HB=$(python3 -c "import math; print(min(6, int(math.log2($MB // 32))))")
    for B in readrandom readwhilescanning; do
      python3 bench.py --exp E7 --num $NUM --cache lru_cache --shard-bits 6 --cache-mb $MB \
        --hipri 0.5 --threads $T --skew 10 --duration $DURATION --bench $B \
        --reps 3 --results results_e7_small.csv || exit 1
      python3 bench.py --exp E7 --num $NUM --cache auto_hyper_clock_cache --shard-bits $HB --cache-mb $MB \
        --threads $T --skew 10 --duration $DURATION --bench $B \
        --reps 3 --results results_e7_small.csv || exit 1
    done
  done
done
echo "E7 (small) finished: $(date)"
