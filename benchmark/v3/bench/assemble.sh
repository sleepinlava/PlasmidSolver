#!/bin/bash
# Assemble one V3 sample with MEGAHIT and keep only final contigs plus the log.
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
S=$(sample_for_task)
SAMP=$D0/$S
[[ -f $SAMP/QC_PASS ]] || { echo "missing QC_PASS for $S"; exit 1; }
W=$SAMP/bench/assembly
mkdir -p "$SAMP/bench"
rm -rf "$W"
echo "host=$(hostname) sample=$S start=$(date -Is) slots=${NSLOTS}"
"$MEGAHIT" -1 "$SAMP/reads/R1.fastq.gz" -2 "$SAMP/reads/R2.fastq.gz" \
  -o "$W" -t "${NSLOTS}" --memory 60000000000 --min-contig-len 200
cp "$W/final.contigs.fa" "$SAMP/bench/contigs.fa"
cp "$W/log" "$SAMP/bench/megahit.log" 2>/dev/null || true
rm -rf "$W"
"$PY" - "$SAMP" <<'PY'
import hashlib, json, sys
from pathlib import Path
samp = Path(sys.argv[1])
contigs = samp / "bench/contigs.fa"
n = bases = 0
with contigs.open() as f:
    for line in f:
        if line.startswith(">"):
            n += 1
        else:
            bases += len(line.strip())
meta = {"sample": samp.name, "contigs": n, "bases": bases,
        "sha256": hashlib.sha256(contigs.read_bytes()).hexdigest()}
(samp / "bench/assembly.json").write_text(json.dumps(meta, indent=2) + "\n")
print(json.dumps(meta), flush=True)
PY
echo "sample=$S done=$(date -Is)"
