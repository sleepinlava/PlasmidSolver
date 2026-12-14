#!/bin/bash
set -euo pipefail
[[ -n ${JOB_ID:-} && $(hostname -s) != icloudmmc && $PWD == /data3/Group7/guobingkang/* ]]
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
echo "$(hostname) $JOB_ID $PWD"
"$V3_PYTHON" -c 'import numpy,sys; print(sys.version,numpy.__version__); assert sys.version_info >= (3,10) and numpy.lib.NumpyVersion(numpy.__version__) >= "1.20.0"'
(cd seed && sha256sum --quiet -c SHA256SUMS)
case $1 in
  source) "$V3_PYTHON" benchmark/v3/source.py ;;
  sample)
    [[ -f READY ]] || { echo "No locked panel, check source log"; exit 1; }
    sha256sum --quiet -c sources.sha256
    "$V3_PYTHON" benchmark/v3/sample.py "$SGE_TASK_ID"
    printf -v sample 'GUT%02d' "$((SGE_TASK_ID+6))"
    (cd "$sample" && sha256sum reads/*.gz *.tsv manifest.json > SHA256SUMS)
    ;;
  *) exit 2 ;;
esac
