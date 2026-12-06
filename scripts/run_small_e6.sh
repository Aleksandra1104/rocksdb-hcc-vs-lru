#!/bin/bash
# E6 (0.5 GB database): where does HyperClockCache's lock-free speed overtake
# LRUCache's better hit rate? 14 threads, skew 10, cache 256 to 512 MB in
# 32 MB steps. 128 MB is added as an anchor below the sweep (E4 at 64 MB is
# the other one), in case HyperClockCache already wins at 256 MB.
# LRU: 64 shards. HyperClock: its default of 1 shard per 32 MB (rounded down
# to a power of two): 128 MB -> 4 shards, 256-480 MB -> 8, 512 MB -> 16.
cd "$(dirname "$0")"; source small_env.sh
READS=${READS_E6:-300000}     # per thread; rounds of about 5-30 s
for MB in 128 256 288 320 352 384 416 448 480 512; do
  HB=$(python3 -c "import math; print(min(6, int(math.log2($MB // 32))))")
  python3 bench.py --exp E6 --num $NUM --cache lru_cache --shard-bits 6 --cache-mb $MB \
    --hipri 0.5 --threads 14 --reads $READS --skew 10 --reps 3 --results results_e6_small.csv || exit 1
  python3 bench.py --exp E6 --num $NUM --cache auto_hyper_clock_cache --shard-bits $HB --cache-mb $MB \
    --threads 14 --reads $READS --skew 10 --reps 3 --results results_e6_small.csv || exit 1
done
echo "E6 (small) finished: $(date)"
