# Parameter reference

[Documentation](../README.md) / Reference · [简体中文](parameters.zh-CN.md)

Nextflow options such as `-profile`, `-c` and `-resume` use one dash.
PlasmidSolver parameters use two. For example, `--platform assembly` on the
command line corresponds to `params.platform = 'assembly'` in a config file.

The tables cover common settings. See [nextflow.config](../../nextflow.config)
for all defaults, [main.nf](../../main.nf) for accepted tool names and startup
checks, and the [installation guide](../getting-started/installation.md) for resource paths.

## Run settings

| Parameter | Default | Meaning |
| --- | --- | --- |
| `--samplesheet` | Required | Local [TSV file](../getting-started/quickstart.md#samplesheet-columns) with one row per sample |
| `--platform` | `illumina` | One of `illumina`, `ont`, `pacbio_hifi`, `hybrid`, `assembly` |
| `--outdir` | `results/plasmid_analysis` | Root for [published files](outputs.md) |
| `--report_plots` | `true` | Embed previews and publish the [figure gallery](../guides/figures.md). `false` skips plotting and keeps upstream analyses and report tables. |
| `--project_name` | `plasmid_analysis` | Project name in the report |
| `--publish_dir_mode` | `copy` | Nextflow publication mode |
| `--resource_identity_cache` | `.nextflow/resource-identity` under the launch directory | Cache for [declared resource identities](../../lib/resource_inputs.nf) |

## Read processing and assembly

| Parameter | Default | Scope |
| --- | --- | --- |
| `--host_reference` | Unset | Fallback reference FASTA for rows without a host reference |
| `--run_fastqc` | `false` | Raw and cleaned short reads in Illumina and hybrid runs |
| `--run_multiqc` | `true` | Illumina, ONT and hybrid runs |
| `--short_read_assembler` | `megahit` | Illumina also supports `metaspades` |
| `--hybrid_assembler` | `opera_ms` | Hybrid also supports `hybridspades` |
| `--polishing_tools` | Empty | Optional `medaka` for ONT |

## Candidate selection

Tool lists accept a list in a config file or a comma-separated string on the
command line. For example, `--plasmid_detection_tools 'genomad,platon'`
selects a subset. Clear an optional tool list with `[]` in a config file
or an empty string on the command line, as in `--plasmid_binning_tools ''`.
geNomad and `--genomad_db` are required on every platform.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `--plasmid_detection_tools` | `genomad,plasme,plasx,platon` | Configured detectors |
| `--consensus_method` | `tiered` | Also accepts `majority_vote`, `intersection`, `single_tool`, `weighted_vote` |
| `--tier_c_short` | `0.975` | Inclusive cutoff below 1,000 bp |
| `--tier_c_long` | `0.997` | Inclusive cutoff from 1,000 bp |
| `--consensus_weights` | `genomad:0.6,platon:0.15,plasme:0.15,plasx:0.1` | Applies only to `weighted_vote` |

Both cutoffs must be finite values in [0, 1]. See the [evidence guide](../guides/interpretation.md#candidate-tiers)
for the meaning of each tier, the rules for fewer detectors and the final
call field. The former `--plasx_annotations` option is rejected when PlasX is selected.

## Other analyses

| Parameter | Default | Scope and constraints |
| --- | --- | --- |
| `--plasmid_binning_tools` | Empty | `gplas2`, `mob_recon` (alias `mob_suite`), `recycler` |
| `--typing_tools` | `plasmidfinder,mob_typer` | Requires candidate contigs |
| `--annotation_tools` | `bakta,amrfinderplus,isescan,integronfinder` | Requires candidate contigs |
| `--comparative_tools` | `mmseqs2` | Sequence comparison across samples |
| `--host_prediction_tools` | `metaphlan` | Community profiling for read inputs |
| `--mag_tools` | Empty | Requires at least one of `metabat2`, `concoct` or `semibin` when enabled. Multiple binners require explicit `das_tool`. |
| `--host_plasmid_linking` | `false` | Separate from community profiling. The default method is `co_abundance`. |

- PlasMAAG has been retired. Remove `plasmaag` from `plasmid_binning_tools` in older configurations or the run will stop before submitting tasks. You can also remove the unused `plasmaag_*` settings.
- gplas2 and Recycler depend on compatible graphs from metaSPAdes or hybridSPAdes in the same run.
- Under `--host_linking_methods`, `sequence` reports exploratory TETRA scores only. CRISPR host linking is unimplemented.
- Optional tools can require extra resources, including `--card_db` for RGI, `--checkm2_db` for CheckM2 and `--gtdbtk_db` for GTDB-Tk.

## Cohort statistics

These options apply to read-based runs. The [cohort workflow](../../subworkflows/cross_sample.nf)
checks sample or group counts before launching each analysis. A launched task
may still report insufficient data after filtering.

| Parameter | Default | Meaning |
| --- | --- | --- |
| `--run_diversity` | `true` | Diversity of shared candidate contigs |
| `--min_diversity_samples` | `3` | Minimum samples for diversity |
| `--run_differential_internal` | `false` | Exploratory pairwise Welch tests |
| `--run_differential_deseq2` | `false` | DESeq2 on integer counts with a `~ group` design |
| `--min_group_replicates` | `3` | Minimum replicates per group for comparisons. At least two groups are needed. |
| `--run_network` | `false` | FastSpar network analysis |
| `--network_min_samples` | `20` | Minimum samples for network analysis. After filtering, at least four features and the minimum sample count must remain. |

**See also** · [Statistical outputs](outputs.md#cohort-statistics) · [Missing results](../guides/interpretation.md#missing-results)
