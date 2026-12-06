#!/bin/bash
# E8 (0.5 GB database): compaction churn. 14 reader threads do skewed lookups
# (skew 10) on a fully cached database (2 GB cache, 64 shards each) while one
# extra thread overwrites random keys at a fixed rate, with compactions on
# (db_bench readwhilewriting). Flushes and compactions create new files whose
# blocks are not in the cache yet, and leave dead blocks of deleted files.
# Write rates: none (readrandom baseline), 4 MB/s and 16 MB/s
# (about 8,300 and 33,000 writes per second of 504-byte entries).
# Each execution gets a real copy of the database (not hard links), so the
# writes cannot touch the master copy.
cd "$(dirname "$0")"; source small_env.sh
for C in lru_cache auto_hyper_clock_cache; do
  python3 bench.py --exp E8 --num $NUM --cache $C --shard-bits 6 --cache-mb 2048 \
    --hipri 0.5 --threads 14 --reads $READS_CACHED --skew 10 \
    --reps 3 --results results_e8_small.csv || exit 1
  for W in 4 16; do
    python3 bench.py --exp E8 --num $NUM --cache $C --shard-bits 6 --cache-mb 2048 \
      --hipri 0.5 --threads 14 --reads $READS_CACHED --skew 10 \
      --bench readwhilewriting --write-mb $W --reps 3 --results results_e8_small.csv || exit 1
  done
done
echo "E8 (small) finished: $(date)"
