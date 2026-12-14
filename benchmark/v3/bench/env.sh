#!/bin/bash
# Shared paths for the V3 benchmark stages (run from the extracted gut_v3 root).
set -euo pipefail
R=/data3/Group7/guobingkang
B=$R/autoplasm-benchmark
D0=$R/autoplasm-gut-v3/gut_v3
PY=$R/envs/annotation/bin/python
BLASTN=$R/envs/annotation/bin/blastn
MAKEBLASTDB=$R/envs/annotation/bin/makeblastdb
MEGAHIT=$B/resources/megahit/bin/megahit
RSCRIPT=$R/envs/r_analysis/bin/Rscript
export PATH=$R/envs/r_analysis/bin:$PATH
export PYTHONPATH=$D0/bench:$B
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

sample_for_task() {
  printf 'GUT%02d' "$((${SGE_TASK_ID:-1} + 6))"
}
