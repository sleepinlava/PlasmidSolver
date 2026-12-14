#!/bin/bash
# Archive V3 benchmark results (and optionally the simulated reads) for transfer.
# Usage: archive.sh [outdir]
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not set}/env.sh"
OUT=${1:-$D0/archive}
S=$(date +%F)
mkdir -p "$OUT"
cd "$D0"

# Fail fast unless the full benchmark finished.
for i in 7 8 9 10 11; do
  s=$(printf 'GUT%02d' "$i")
  [[ -f $s/QC_PASS && -f $s/bench/contigs.fa && -f $s/bench/truth.tsv ]] || {
    echo "incomplete sample $s"; exit 1; }
  [[ -d $s/bench/eval ]] || { echo "missing eval for $s"; exit 1; }
done
[[ -f bench/pooled_metrics.tsv && -f bench/report.md ]] || { echo "missing pooled results"; exit 1; }

# 1. Results archive: metadata, assemblies, truth, per-tool normalised outputs,
#    consensus replay and scoring. Raw detector intermediates and FASTQ stay out.
result_list=$OUT/results.files
: > "$result_list"
for path in READY panel.json background.json sources.sha256 \
            params.json README.md benchmark/gut_v2.py benchmark/v3 \
            bench/label_truth.py bench/pool.py bench/*.sh bench/report.md \
            bench/*.tsv bench/README.md bench/blastdb/truth.*.json \
            seed; do
  [[ -e $path ]] && printf '%s\n' "$path" >> "$result_list"
done
for i in 7 8 9 10 11; do
  s=$(printf 'GUT%02d' "$i")
  for path in "$s/manifest.json" "$s/composition.tsv" "$s/read_counts.tsv" \
              "$s/SHA256SUMS" "$s/QC_PASS" "$s/bench/assembly.json" \
              "$s/bench/contigs.fa" "$s/bench/truth.tsv" "$s/bench/truth.log"; do
    [[ -e $path ]] && printf '%s\n' "$path" >> "$result_list"
  done
  for tool in genomad platon plasme plasx; do
    d=$s/bench/detect/$tool
    for path in "$d/receipt.json" "$d/aligned.tsv" "$d/metrics.tsv" "$d/metrics.json" \
                "$d/$s.platon.tsv" "$d/$s.plasme.tsv" "$d/$s.plasx.tsv"; do
      [[ -e $path ]] && printf '%s\n' "$path" >> "$result_list"
    done
  done
  [[ -e $s/bench/detect/genomad/raw/contigs_summary/contigs_plasmid_summary.tsv ]] && \
    printf '%s\n' "$s/bench/detect/genomad/raw/contigs_summary/contigs_plasmid_summary.tsv" >> "$result_list"
  [[ -e $s/bench/detect/run_receipt.json ]] && printf '%s\n' "$s/bench/detect/run_receipt.json" >> "$result_list"
  for path in "$s"/bench/replay/*/consensus.tsv "$s"/bench/eval/*/aligned.tsv "$s"/bench/eval/*/metrics.tsv; do
    [[ -e $path ]] && printf '%s\n' "$path" >> "$result_list"
  done
done
for path in logs/v3*.o* logs/*.log; do
  [[ -e $path ]] && printf '%s\n' "$path" >> "$result_list"
done
tar -czf "$OUT/gut_v3_results_$S.tar.gz" -T "$result_list"
( cd "$OUT" && sha256sum "gut_v3_results_$S.tar.gz" > "gut_v3_results_$S.tar.gz.sha256" )

# 2. Reads archive: FASTQ are already gzip; store without recompressing.
tar -cf "$OUT/gut_v3_reads_$S.tar" GUT0[7-9]/reads GUT1[01]/reads
( cd "$OUT" && sha256sum "gut_v3_reads_$S.tar" > "gut_v3_reads_$S.tar.sha256" )

ls -lh "$OUT"/gut_v3_*_"$S".tar*
