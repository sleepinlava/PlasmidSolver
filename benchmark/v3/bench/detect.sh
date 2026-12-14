#!/bin/bash
# Run the four frozen plasmid-detection tools on one V3 assembly.
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
S=$(sample_for_task)
SAMP=$D0/$S
D=$SAMP/bench
OUT=$D/detect
THREADS=${NSLOTS:-8}
[[ -f $D/contigs.fa && -f $D/truth.tsv ]] || { echo "missing contigs/truth for $S"; exit 1; }
mkdir -p "$OUT"
echo "host=$(hostname) sample=$S start=$(date -Is) threads=$THREADS"

run_tool() {
  local tool=$1
  if [ -f "$OUT/$tool/receipt.json" ] && grep -q '"status": "success"' "$OUT/$tool/receipt.json"; then
    echo "$tool already success"; return
  fi
  rm -rf "$OUT/$tool"
  echo "tool=$tool start=$(date -Is)"
  case "$tool" in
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
  esac
  echo "tool=$tool done=$(date -Is)"
}

run_tool genomad
run_tool platon
run_tool plasme
run_tool plasx
echo "sample=$S done=$(date -Is)"
