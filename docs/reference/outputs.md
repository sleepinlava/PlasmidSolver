# Output files

[Documentation](../README.md) / Reference · [简体中文](outputs.zh-CN.md)

Paths below are relative to `--outdir`, which defaults to
`results/plasmid_analysis`. The folders present depend on the platform,
enabled tools and available inputs.

## Reports

| Path | What it tells you |
| --- | --- |
| `report/report.html`, `report/report.md` | Sample counts, candidate tiers when available and observed analysis stages |
| `report/figures/index.html`, `report/figures/index.json` | [Figure gallery](../guides/figures.md), file inventory and notes on omitted plots. Disable with `--report_plots false` |
| `report/figures/*.{pdf,svg,png,tsv}` | Editable vectors, 600 dpi images and selected plotting tables or label keys |
| `report/methods.md` | Methods and recorded runtime information |
| `report/report_data.json` | Machine-readable sample summaries, section states, checksums and runtime commands |
| `report/report_inputs.json` | Settings and the records used to build this report |
| `pipeline_info/report.html` | Nextflow task execution and resource use |
| `pipeline_info/timeline.html` | Scheduling and duration of tasks |

The [report generator](../../bin/generate_report.R) reads records for the
current run. In `report_data.json`, a section can have `observed_outputs`
(recorded results), `provided_input` (such as a supplied assembly) or
`not_observed` (no record). A file left in the output directory by another run
does not make that section present.

The HTML report embeds previews. The Markdown report links to the gallery.
When moving a report, keep `figures/` beside both files. See the
[figure reference](figures.md#gallery-files) for the table behind each plot.

## Files by stage

| Directory | Contents |
| --- | --- |
| `00_input_validation/`, `01_qc/` | Input conversion, read QC and host read removal |
| `02_assembly/`, `03_assembly_qc/` | Assemblies, quality assessment, coverage and optional polishing |
| `04_plasmid_detection/` | Tool predictions, consensus and structure tables |
| `05_plasmid_binning/` | [Optional binning results](../guides/workflow.md#optional-plasmid-binning). Absent by default in a new output directory. |
| `06_plasmid_typing/` | Typing results for candidate contigs |
| `07_host_prediction/` | Community profiles, optional MAG analysis and host evidence |
| `08_annotation/`, `09_comparative_genomics/` | Annotations and sequence comparisons |
| `10_abundance/`, `tables/` | Sample measurements, shared reference and cohort tables |
| `11_diversity/`, `12_network/` | Diversity, differential analysis and network outputs when eligible |

## Candidate files

Under `04_plasmid_detection/`, replace `S1` with the samplesheet ID.

| File | Unit |
| --- | --- |
| `consensus/S1.plasmid_predictions.tsv` | Individual tool predictions |
| `consensus/S1.plasmid_consensus.tsv` | One decision per reported contig, covering every input contig in tiered mode |
| `consensus/S1.plasmid_contigs.fasta` | Sequences with `plasmid_call = plasmid` |
| `structure/S1.plasmid_structure.tsv` | Structural evidence for selected contigs, including `is_circular` |

Use the pair `sample_id`, `contig_id` to identify a local contig.
[Interpret a PlasmidSolver report](../guides/interpretation.md) explains how
to reconcile the files with the sample summary.

## Shared abundance

Only read-based runs produce these files. Under
`10_abundance/shared_reference/catalogue/`, `reference.fasta` holds the shared
sequences, `sources.tsv` maps local IDs to shared IDs, `features.tsv` records
membership, and `samples.tsv` records the input status for each sample.
`manifest.json` captures the catalogue definition and checksums.

| File | Contents |
| --- | --- |
| `tables/contig_abundance.tsv` | All shared features, keyed by `contig_id` and `sample_id` |
| `tables/plasmid_abundance.tsv` | Candidate subset of the same measurements, keyed by `plasmid_id` and `sample_id` |
| `tables/sample_states.tsv` | Feature counts, alignment totals and `quantification_status` per sample |
| `tables/method.json` | Mapper, read filters, count units and reference definition |
| `tables/statistics_inputs/validation.json` | Validation summary and input checksums for the tables passed to statistics |

Both abundance tables use shared feature IDs. `coverage`, `tpm` and `rpkm`
describe abundance. `raw_count` counts eligible primary read alignments.
Each eligible mate of a pair contributes separately.

| `quantification_status` | Meaning |
| --- | --- |
| `empty_catalogue` | No features in the full shared reference |
| `measured_zero` | The reference has features and the sample has zero eligible alignments across all of them |
| `measured` | The sample has eligible alignments to the full reference, possibly none to candidate features |

The [input validator](../../bin/validate_statistics_inputs.py) requires a
measurement for every expected sample–feature pair. Missing measurements
fail validation. A recorded zero is valid.

## Cohort statistics

Diversity and the internal differential analysis use the shared candidate
contig table. Each feature represents a distinct sequence. A complete
plasmid may span several contigs, and several sequences may belong to one
family. See [sample requirements](parameters.md#cohort-statistics).

| Location | Files |
| --- | --- |
| `11_diversity/candidate_plasmid_contigs/` | `diversity_metrics.tsv`, `bray_curtis_matrix.tsv`, `diversity_status.json` and optional `differential_abundance.tsv` |
| `11_diversity/` | Optional DESeq2 results in `differential_plasmids.tsv` and model status in `deseq2_status.tsv` |
| `12_network/` | `network_status.json` and `fastspar_input.tsv` after preparation. Eligible runs also produce `correlation.tsv` and `covariance.tsv`. |

Bray–Curtis uses coverage proportions normalized by the total for each sample.
Distances involving zero-total samples are `NA`. The `input_table_md5` field
identifies the measurement table. The catalogue has its own manifest.
Internal Welch tests are exploratory and do not adjust for confounding or
repeated measurements.

## Batch summaries

Each run keeps its own outputs. See the [guide to reviewing batches](../guides/batches.md).

**See also** · [Missing results](../guides/interpretation.md#missing-results) · [Workflow](../guides/workflow.md)
