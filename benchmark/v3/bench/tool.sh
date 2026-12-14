#!/bin/bash
# Run one frozen plasmid-detection tool for one V3 sample.
# Usage (via qsub -t): tool.sh <genomad|platon|plasme|plasx>
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
S=$(sample_for_task)
TOOL=${1:?usage: tool.sh <genomad|platon|plasme|plasx>}
SAMP=$D0/$S
D=$SAMP/bench
OUT=$D/detect
THREADS=${NSLOTS:-8}
[[ -f $D/contigs.fa && -f $D/truth.tsv ]] || { echo "missing contigs/truth for $S"; exit 1; }
mkdir -p "$OUT"
if [ -f "$OUT/$TOOL/receipt.json" ] && grep -q '"status": "success"' "$OUT/$TOOL/receipt.json"; then
  echo "$TOOL already success for $S"; exit 0
fi
rm -rf "$OUT/$TOOL"
echo "host=$(hostname) sample=$S tool=$TOOL start=$(date -Is) threads=$THREADS"
case "$TOOL" in
  genomad)
    "$PY" "$B/targeted_genomad.py" --sample "$S" --fasta "$D/contigs.fa" --truth "$D/truth.tsv" \
      --database "$R/db/genomad/genomad_db" --prefix "$R/envs/dbcheck-genomad" \
      --out "$OUT/genomad" --threads "$THREADS"
    ;;
  platon)
    "$PY" "$B/targeted_platon.py" --sample "$S" --fasta "$D/contigs.fa" --truth "$D/truth.tsv" \
      --database "$R/db/platon" --prefix "$B/envs/platon" \
      --script "$B/frozen_pipeline_v2/bin/platon_checked.py" --out "$OUT/platon" --threads "$THREADS"
    ;;
  plasme)
    "$PY" "$B/targeted_plasme.py" --sample "$S" --fasta "$D/contigs.fa" --truth "$D/truth.tsv" \
      --prepared "$B/resources/plasme-prepared" --source "$B/resources/plasme-source" \
      --prefix "$R/envs/plasme" --out "$OUT/plasme" --threads "$THREADS"
    ;;
  plasx)
    "$PY" "$B/targeted_plasx.py" --sample "$S" --fasta "$D/contigs.fa" --truth "$D/truth.tsv" \
      --prepared "$B/resources/plasx-complete" \
      --anvio-prefix "$R/envs/plasx-anvio" --plasx-prefix "$B/envs/plasx" \
      --out "$OUT/plasx" --threads "$THREADS" --splits 32
    ;;
  *) echo "unknown tool: $TOOL"; exit 2 ;;
esac
echo "sample=$S tool=$TOOL done=$(date -Is)"
