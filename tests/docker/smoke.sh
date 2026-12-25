#!/usr/bin/env bash
# Never pull a missing local image during the checks.
set -euo pipefail
cd "$(dirname "$0")/../.."
engine=${CONTAINER_ENGINE:-docker}
run=("$engine" run --rm --pull=never --network none)
runner=${RUNNER_IMAGE:-plasmidsolver:local}

config=$("${run[@]}" "$runner")
grep -Fx "manifest.name = 'PlasmidSolver'" <<< "$config"
grep -Fx 'docker.enabled = true' <<< "$config"
grep -Fx 'params.plasmid_binning_tools = []' <<< "$config"
grep -Fx "process.'withName:PLASX'.container = 'plasmidsolver-plasx:latest'" <<< "$config"
grep -Fx "process.'withName:PLASX_ANNOTATE'.container = 'plasmidsolver-plasx-anvio:latest'" <<< "$config"

# File checksums below cover tracked files only. Also catch obsolete files
# left in a launcher that was built from an older checkout.
retired=$("${run[@]}" --entrypoint bash "$runner" -ec '
    shopt -s globstar nullglob nocaseglob
    printf "%s\n" **/*plasmaag*
')
if [[ -n "$retired" ]] || grep -qi 'plasmaag' <<< "$config"; then
    echo 'The launcher still includes PlasMAAG files or settings' >&2
    exit 1
fi

# A config parse alone does not load the pipeline's DSL2 modules.
if output=$("${run[@]}" "$runner" run . -profile docker -ansi-log false 2>&1); then
    echo 'The pipeline accepted a missing samplesheet' >&2
    exit 1
fi
echo "$output"
grep -Fxq 'ERROR: --samplesheet is required' <<< "$output"

# Check the image itself without mounting the checkout over it.
git ls-files -z -- main.nf nextflow.config modules.json \
    assets/plasmid_report.Rmd assets/plasmidsolver.mplstyle bin/ conf/ envs/ lib/ modules/ subworkflows/ \
    ':!bin/*.sh' ':!modules/**/tests/**' |
    xargs -0 sha256sum |
    "${run[@]}" -i --entrypoint sha256sum "$runner" --check --quiet -

"${run[@]}" plasmidsolver-r-analysis:latest Rscript -e \
    'stopifnot(rmarkdown::pandoc_available(), requireNamespace("digest", quietly=TRUE))'
"${run[@]}" --entrypoint bash plasmidsolver-plasme:1.1 -euc '
    python3 /usr/local/bin/plasme_runtime.py -h >/dev/null
    python3 -c "import Bio, pandas, torch; assert torch.__version__ == \"1.11.0\""
    blastn -version
    diamond version
'
"${run[@]}" --entrypoint bash plasmidsolver-plasx:latest -euc '
    python3 -c "import pandas, numba, blosc"
    mmseqs version
'
"${run[@]}" --entrypoint bash plasmidsolver-plasx-anvio:latest -euc '
    python3 -c "import pandas, numba, pysam"
    diamond version
    hmmsearch -h >/dev/null
'
