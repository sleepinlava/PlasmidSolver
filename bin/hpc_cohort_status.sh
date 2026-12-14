#!/usr/bin/env bash
set -euo pipefail

# Read-only snapshot for the PRJNA664754 cohort on icloudmmc.
timeout 45s ssh -F /dev/null -T -p 20020 \
    -i "$HOME/.ssh/id_ed25519_icloudmmc" -o IdentitiesOnly=yes \
    -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=10 \
    guobingkang@172.18.5.221 'bash -s' <<'REMOTE'
set -eo pipefail
cd /data3/Group7/guobingkang
source bin/hpc-env.sh

printf '\n## 北京时间与主机\n'
TZ=Asia/Shanghai date '+%F %T %Z'
hostname
command -v qstat

printf '\n## /data3\n'
df -hP /data3

printf '\n## SGE 队列与批次主作业\n'
queue=$(qstat -u guobingkang)
printf '%s\n' "$queue" | awk '
    $1 ~ /^[0-9]+$/ { states[$5]++ }
    $3 ~ /^nf_(az|cp|ca|lv)[0-9][0-9]$/ || $3 ~ /^cohort/ {
        print $1, $3, $5
        if ($3 ~ /^nf_/ && ++masters[$3] > 1)
            print "DUPLICATE_MASTER", $3
    }
    END { for (state in states) print "TOTAL", state, states[state] }
'

printf '\n## 控制器事件\n'
actions=logs/cohort-controller.actions.log
awk '
    $2 == "BATCH_OK_CLEANED" && $3 ~ /^(az|cp|ca|lv)[0-9][0-9]$/ { completed[$3] = 1 }
    END {
        for (batch in completed) count++
        printf "BATCH_OK_CLEANED %d/31 unique batches\n", count
    }
' "$actions"
tail -20 "$actions"

printf '\n## Nextflow 批次日志与 PlasMAAG 最新事件\n'
shopt -s nullglob
for log in logs/cohort-{az,cp,ca,lv}[0-9][0-9].nextflow.log; do
    awk '
        /status: COMPLETED; exit: 0([;[:space:]]|$)/ { ok++ }
        /status: COMPLETED; exit: -?[0-9]+/ && !/status: COMPLETED; exit: 0([;[:space:]]|$)/ { nonzero++ }
        /Cached process/ { cached++ }
        /ERROR ~|Error executing process|status: FAILED/ { last_error = $0 }
        /PLASMAAG \(plasmaag_cohort_.*status:/ { plasmaag = $0 }
        END {
            printf "%s exit0=%d nonzero=%d cached=%d\n", FILENAME, ok, nonzero, cached
            if (last_error != "") printf "  last error: %.400s\n", last_error
            if (plasmaag != "") printf "  PlasMAAG: %.500s\n", plasmaag
        }
    ' "$log"
done
REMOTE
