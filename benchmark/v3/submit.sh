#!/bin/bash
set -euo pipefail
[[ $(hostname -s) == icloudmmc && $PWD == /data3/Group7/guobingkang/* ]]
command -v qsub
if command -v sbatch >/dev/null; then exit 1; fi
qhost | head -20 || true
df -h /data3
mkdir -p logs
[[ ! -e jobs.tsv ]] || { echo "Existing submission. Check jobs.tsv and qstat."; exit 1; }
args=(-clear -terse -cwd -q all.q -l vf=8G -pe smp 1 -binding linear:1 -S /bin/bash -j y -o "$PWD/logs")
py=${V3_PYTHON:-/data3/Group7/guobingkang/conda/bin/python}
[[ -x $py ]] || { echo "Set V3_PYTHON to an absolute python path"; exit 1; }
src=$(qsub "${args[@]}" -N gutv3_source -v "V3_PYTHON=$py" benchmark/v3/job.sh source)
[[ $src =~ ^[0-9]+$ ]]
printf 'source\t%s\n' "$src" > jobs.tsv
arr=$(qsub "${args[@]}" -N gutv3_reads -v "V3_PYTHON=$py" -hold_jid "$src" -t 1-5 -tc 2 benchmark/v3/job.sh sample)
printf 'reads\t%s\n' "$arr" >> jobs.tsv
cat jobs.tsv
