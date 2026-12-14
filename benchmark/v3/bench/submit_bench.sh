#!/bin/bash
# Submit the V3 benchmark stages as SGE array jobs with stage barriers.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$D0"
[[ -f READY ]] || { echo "panel not locked (READY missing)"; exit 1; }
for i in 7 8 9 10 11; do
  S=$(printf 'GUT%02d' "$i")
  [[ -f $S/QC_PASS ]] || { echo "missing $S/QC_PASS"; exit 1; }
done
mkdir -p logs
[[ ! -e bench/jobs.tsv ]] || { echo "Existing benchmark submission: bench/jobs.tsv"; exit 1; }

args=(-clear -terse -cwd -q all.q -S /bin/bash -j y -o "$D0/logs" -v "V3_BENCH_DIR=$D0/bench")
submit() {
  local out id
  out=$(qsub "${args[@]}" "$@")
  # qsub -terse prints <jobid> for scalar jobs and <jobid>.<tasks>:1 for arrays.
  id=${out%%.*}
  [[ $id =~ ^[0-9]+$ ]] || { echo "unexpected qsub output: $out" >&2; exit 1; }
  printf '%s\n' "$id"
}

asm=$(submit -N v3asm -pe smp 8 -l vf=8G -t 1-5 -tc 2 "$D0/bench/assemble.sh")
printf 'assemble\t%s\n' "$asm" > bench/jobs.tsv
tru=$(submit -N v3truth -pe smp 8 -l vf=4G -t 1-5 -tc 2 -hold_jid "$asm" "$D0/bench/truth.sh")
printf 'truth\t%s\n' "$tru" >> bench/jobs.tsv
tool_jobs=()
for tool in genomad platon plasme plasx; do
  id=$(submit -N "v3_$tool" -pe smp 8 -l vf=8G -t 1-5 -tc 2 -hold_jid "$tru" "$D0/bench/tool.sh" "$tool")
  printf '%s\t%s\n' "$tool" "$id" >> bench/jobs.tsv
  tool_jobs+=("$id")
done
det=$(IFS=,; echo "${tool_jobs[*]}")
rep=$(submit -N v3replay -pe smp 1 -l vf=2G -t 1-5 -tc 2 -hold_jid "$det" "$D0/bench/replay.sh")
printf 'replay\t%s\n' "$rep" >> bench/jobs.tsv
pool=$(submit -N v3pool -pe smp 1 -l vf=2G -hold_jid "$rep" "$D0/bench/pool.sh")
printf 'pool\t%s\n' "$pool" >> bench/jobs.tsv
cat bench/jobs.tsv
