# Figure reference

[Documentation](../README.md) / Reference · [简体中文](figures.zh-CN.md)

The [report task](../../modules/cross_sample/report.nf) calls
[plot_report.py](../../bin/plot_report.py) when `--report_plots` is enabled.
For a runnable example, see [Read and redraw statistical figures](../guides/figures.md).

## Gallery inputs

The standalone command requires `--report-data` and `--output`. The latter
must be a new or empty directory. Each optional TSV adds figures when it
contains suitable measurements. Paths in the table are relative to the
[run output directory](outputs.md).

| Argument | File | Figure IDs |
| --- | --- | --- |
| `--report-data` | `report/report_data.json` | `sample_counts`, including tier counts when available |
| `--abundance` | `tables/plasmid_abundance.tsv` | `paired`, `accumulation`, `rank`, `heatmap` |
| `--alpha` | `11_diversity/candidate_plasmid_contigs/diversity_metrics.tsv` | `alpha_diversity`, also supplies group labels |
| `--beta` | `11_diversity/candidate_plasmid_contigs/bray_curtis_matrix.tsv` | `beta_diversity` and, with suitable groups, `dispersion` |
| `--welch` | `11_diversity/candidate_plasmid_contigs/differential_abundance.tsv` | `welch_1`, `effects_1` and further contrasts |
| `--deseq2` | `11_diversity/differential_plasmids.tsv` | `deseq2_1` and further contrasts |
| `--correlation` | `12_network/correlation.tsv` | `correlation` |
| `--covariance` | `12_network/covariance.tsv` | `covariance` |

Nextflow uses `--manifest` with files staged in the report task. The renderer
resolves those paths relative to the manifest. A published copy of
`report_inputs.json` may lack its staged files. When redrawing from published
results, use the explicit arguments above. Supply each input only once.

`--html` edits a freshly rendered HTML file in place. Put the gallery under
the HTML file's parent directory so the download links can use relative paths.

## Gallery files

The workflow publishes the gallery under `report/figures/`. Its `index.json`
contains `simulated`, `figures` and `notes`. Each figure records its `id`,
`title`, `caption`, `width_mm` and downloadable `files`. Use the companion
tables to look up abbreviated labels.

| Table | How to read it |
| --- | --- |
| `samples.tsv`, `paired.tsv` | Map positions to sample IDs and compare local counts with positive-coverage shared counts. |
| `accumulation.tsv`, `prevalence.tsv` | Accumulation is the expected number of features observed without replacement. Prevalence uses all samples. Mean relative shares use only samples with positive totals. |
| `heatmap.tsv` | Row and column order matches the figure. Values are row z-scores of log₂(1 + coverage). |
| `coordinates.tsv`, `dispersion.tsv` | The first two principal coordinates locate samples. Dispersion uses distances to group means on all positive axes. |
| `effects_1.tsv` | Row labels identify the first 20 or fewer finite Hedges g estimates for the contrast in input order. |
| `correlation_order.tsv`, `covariance_order.tsv` | Matrix positions identify the features shown. The plots omit the diagonal. |

## Display limits

- **Abundance** plots stop above 100,000 features or 3,000,000 sample–feature pairs. Above 32 samples, `paired` becomes a scatter plot. The clustered heatmap needs 2–60 samples and at least two variable rows. It displays up to 30 rows.
- **Distances** use up to 256 samples. Missing distances stay missing. The dispersion panel needs at least two groups, at least two retained samples in each group and no ungrouped samples. This panel is descriptive.
- **Diversity and differential tables** have a 32 MiB limit per input. **Network matrices** show at most the first 120 features in input order.

These limits affect display only. Consult the full [numerical outputs](outputs.md#cohort-statistics)
and the gallery notes when a panel is absent.

## Single-figure inputs

[plot_table.py](../../bin/plot_table.py) takes a plot type, a tab-separated
table and an output prefix. Use `--width 89` (default) or `--width 183` in
millimetres. `--caption` adds a short label. Supply finite values and unique
column names. The [example tables](../../examples/statistical_figures/source/)
contain simulated data.

| Type | Required columns and conventions |
| --- | --- |
| `accumulation` | `scope`, `n_samples`, `mean`, `p025`, `p975`. Supply the interval endpoints. The report's `accumulation.tsv` uses a different schema. |
| `rank` | `rank` and at least one percentage column ending in `_pct`, with values greater than 0 and at most 100. |
| `forest` | `feature`, `g`. Optionally provide both `ci_low` and `ci_high`. |
| `dispersion` | `group` and a nonnegative distance column. The default is `Bray`. Use `--metric PCoA` with the report's `dispersion.tsv`. |
| `heatmap` | `feature` and one column of precomputed row z-scores per sample. Input order is preserved. |
| `paired` | `sample`, `local`, `shared`. Each sample label must be unique. |

The [synthetic atlas](../../examples/statistical_figures/build_atlas.py)
has its own fixtures, [dependencies](../../examples/statistical_figures/atlas/requirements.txt)
and panels. Its simulated intervals and permutation tests are separate from
the automated report.
