#!/bin/bash
# BLAST-label assembled contigs against the locked panel and declared backgrounds.
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
S=$(sample_for_task)
SAMP=$D0/$S
[[ -f $SAMP/bench/contigs.fa ]] || { echo "missing contigs for $S"; exit 1; }
mkdir -p "$D0/bench/blastdb"
echo "host=$(hostname) sample=$S start=$(date -Is) slots=${NSLOTS}"
"$PY" "$D0/bench/label_truth.py" \
  --sample "$S" --contigs "$SAMP/bench/contigs.fa" \
  --genomes "$D0/genomes" --panel "$D0/panel.json" --raw "$D0/raw" \
  --cache "$D0/bench/blastdb" --out "$SAMP/bench/truth.tsv" \
  --log "$SAMP/bench/truth.log" \
  --blastn "$BLASTN" --threads "${NSLOTS}"
echo "sample=$S done=$(date -Is)"
