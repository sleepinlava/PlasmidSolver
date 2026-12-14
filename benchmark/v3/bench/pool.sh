#!/bin/bash
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
cd "$D0"
"$PY" "$D0/bench/pool.py"
