#!/bin/bash
# Replay the production consensus rules on four-tool evidence and score every arm.
set -euo pipefail
source "${V3_BENCH_DIR:?V3_BENCH_DIR not passed by qsub}/env.sh"
S=${1:-$(sample_for_task)}
SAMP=$D0/$S
D=$SAMP/bench
OUT=$D/detect
[[ -f $D/truth.tsv ]] || { echo "missing truth for $S"; exit 1; }
for tool in genomad platon plasme plasx; do
  [[ -f $OUT/$tool/receipt.json ]] || { echo "missing $tool receipt"; exit 1; }
  grep -q '"status": "success"' "$OUT/$tool/receipt.json" || { echo "$tool not successful"; exit 1; }
done
# Platon writes <sample>.tsv; the production parser keys on '.platon.'.
cp -f "$OUT/platon/$S.tsv" "$OUT/platon/$S.platon.tsv"
echo "host=$(hostname) sample=$S start=$(date -Is)"

"$PY" - "$D" "$OUT" "$S" "$B" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[4])
from common import TOOLS, sha256
d, out, sample = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
files = {
    'genomad': out / 'genomad/raw/contigs_summary/contigs_plasmid_summary.tsv',
    'platon': out / f'platon/{sample}.platon.tsv',
    'plasx': out / f'plasx/{sample}.plasx.tsv',
    'plasme': out / f'plasme/{sample}.plasme.tsv',
}
missing = [str(p) for p in files.values() if not p.is_file()]
if missing:
    raise SystemExit('missing tool output: ' + '; '.join(missing))
json.dump({'status': 'success', 'tools': {t: 'success' for t in TOOLS},
           'output_sha256': {t: sha256(f) for t, f in files.items()}},
          open(out / 'run_receipt.json', 'w'), indent=2)
PY

rm -rf "$D/replay" "$D/eval"
"$PY" "$B/replay_consensus.py" \
  --script "$B/frozen_pipeline_v2/bin/plasmid_consensus.R" \
  --fasta "$D/contigs.fa" --sample "$S" \
  --genomad "$OUT/genomad/raw/contigs_summary/contigs_plasmid_summary.tsv" \
  --platon "$OUT/platon/$S.platon.tsv" \
  --plasx "$OUT/plasx/$S.plasx.tsv" \
  --plasme "$OUT/plasme/$S.plasme.tsv" \
  --successful-run-receipt "$OUT/run_receipt.json" \
  --out "$D/replay"

for arm in G G+X ALL-majority ALL-intersection ALL-weighted-legacy ALL-weighted-equal \
           LOO-plasme LOO-plasx LOO-platon; do
  "$PY" "$B/evaluate.py" --fasta "$D/contigs.fa" --truth "$D/truth.tsv" \
    --consensus "$D/replay/$arm/consensus.tsv" --sample "$S" --out "$D/eval/$arm"
done
echo "sample=$S done=$(date -Is)"
