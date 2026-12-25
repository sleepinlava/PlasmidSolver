#!/usr/bin/env bash
# Exercise Nextflow -> host Docker daemon -> R task with controlled inputs.
set -euo pipefail
cd "$(dirname "$0")/../.."
engine=${CONTAINER_ENGINE:-docker}
runner=${RUNNER_IMAGE:-plasmidsolver:local}
socket=${CONTAINER_SOCKET:-/var/run/docker.sock}
[[ -S "$socket" ]] || { echo "Missing container socket: $socket" >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'if [[ -f "$tmp/.nextflow.log" ]]; then tail -n 80 "$tmp/.nextflow.log" >&2; fi' ERR
export PYTHONPATH="$PWD/tests"
python3 -B -c 'import sys, pathlib, run_report_inputs as test; test.prepare(pathlib.Path(sys.argv[1]))' "$tmp/fixture"

# Use the report harness only. Keep booleans typed and record the actual task image.
cat > "$tmp/report.config" <<'CONFIG'
params.run_late = false
params.fail_late = false
params.publish_dir_mode = 'copy'
docker.enabled = true
docker.runOptions = '--pull=never --network none --user $(id -u):$(id -g) -e HOME=/tmp'
trace.fields = 'name,status,container'
CONFIG

# Stage the bundled workflow where the host daemon can mount its files too.
user_flags=(--user "$(id -u):$(id -g)" --group-add "$(stat -c %g "$socket")")
socket_flags=()
if [[ "$engine" == podman ]]; then
    # Rootless Podman maps container root to the caller. Its API socket
    # requires this SELinux option on the launcher only.
    user_flags=()
    socket_flags=(--security-opt label=disable)
fi
run=("$engine" run --rm --pull=never --network none "${user_flags[@]}" -e HOME=/tmp -v "$tmp:$tmp:z" -w "$tmp")
"${run[@]}" --entrypoint cp "$runner" -R /opt/plasmidsolver "$tmp/project"
mkdir -p "$tmp/project/tests/nextflow"
cp tests/nextflow/report_inputs.nf "$tmp/project/tests/nextflow/"
"${run[@]}" "${socket_flags[@]}" -v "$socket:/var/run/docker.sock" \
    "$runner" -C "$tmp/report.config" run "$tmp/project/tests/nextflow/report_inputs.nf" \
    -ansi-log false -with-trace "$tmp/trace.tsv" --fixture_dir "$tmp/fixture" --outdir "$tmp/out"
test -s "$tmp/out/report/figures/sample_counts.pdf"
test -s "$tmp/out/report/figures/index.html"
grep -F $'COMPLETED\tplasmidsolver-r-analysis:latest' "$tmp/trace.tsv"
python3 -B -c 'import sys, pathlib, run_report_inputs as test; test.check_report(pathlib.Path(sys.argv[1]), 1, False)' "$tmp/out"
