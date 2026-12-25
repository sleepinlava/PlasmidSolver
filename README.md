# PlasmidSolver

[Documentation](docs/README.md) · [Installation](docs/getting-started/installation.md) · [Docker builds and CI/CD](containers/README.md) · [Quickstart](docs/getting-started/quickstart.md) · [Parameters](docs/reference/parameters.md) · [Outputs](docs/reference/outputs.md) · [简体中文](README.zh-CN.md)

PlasmidSolver is a Nextflow DSL2 pipeline for metagenomic plasmid analysis.
It identifies candidate plasmid contigs from sequencing reads or existing
assemblies, then types, annotates and compares them. Each sample gets a
candidate FASTA file and a table of evidence for individual calls.
With read inputs, PlasmidSolver also measures abundance across samples against
a shared sequence reference.

## Get started

To preview the figures without sequencing data, [try the simulated example](docs/guides/figures.md#try-the-example).
It uses the Python plotting dependencies and produces a five-figure gallery.

From the repository root, check that Nextflow can load the configuration.
This step requires Java and Nextflow and runs without input data or databases.

```bash
nextflow config -profile conda -flat .
```

For paired Illumina reads, follow the [installation guide](docs/getting-started/installation.md)
to set up Conda and record local resource paths in `resources.config`.
Prepare a [tab-separated samplesheet](docs/getting-started/quickstart.md)
named `samples.tsv`, then run the pipeline.

```bash
nextflow run . -profile conda -c resources.config \
    --platform illumina --samplesheet samples.tsv --outdir results/run1
```

Open **`results/run1/report/report.html`** for the analysis summary and
statistical figures. Choose **All figures and downloads** to open
`report/figures/index.html` and download PDF, SVG and 600 dpi PNG files.
See the [plotting guide](docs/guides/figures.md)
to redraw a figure or the [results guide](docs/guides/interpretation.md)
to trace a sample's candidate count back to individual contigs.

## Supported inputs

Choose one `--platform` per run. The [workflow guide](docs/guides/workflow.md)
describes which analyses each mode supports.

| Platform | Input | Default assembly |
| --- | --- | --- |
| `illumina` | Paired-end FASTQ | MEGAHIT |
| `ont` | Oxford Nanopore FASTQ, BAM or POD5 | metaFlye |
| `pacbio_hifi` | PacBio HiFi FASTQ or BAM | hifiasm-meta |
| `hybrid` | Paired Illumina reads and Oxford Nanopore reads | OPERA-MS |
| `assembly` | Assembled FASTA | Uses the supplied contigs |

## What the results mean

- **Per sample**, PlasmidSolver combines geNomad, PLASMe, PlasX and Platon by
  default. The [three evidence tiers](docs/guides/interpretation.md#candidate-tiers)
  describe support for a candidate. A contig may represent only part of a plasmid.
- **[Plasmid binning](docs/guides/workflow.md#optional-plasmid-binning)** is off by default.
  MOB-recon, gplas2 and Recycler produce separate results. If you used PlasMAAG,
  remove `plasmaag` from [`plasmid_binning_tools`](docs/reference/parameters.md#other-analyses)
  before running this version.
- **Across samples**, read-based runs quantify distinct sequences on a common
  reference. The [abundance tables](docs/reference/outputs.md#shared-abundance)
  use different identifiers from the per-sample reports.

For multiple runs, [review completed batches](docs/guides/batches.md) to reconcile group assignments and report counts.

## Development

[Project plan and board](docs/development/project.md) · [Source layout and naming](docs/development/repository.md) · [Contributing and review](CONTRIBUTING.md) · [Changelog and upgrades](CHANGELOG.md)

The [synthetic atlas](examples/statistical_figures/README.md) provides
additional plotting examples for visual checks.
See the [developer guide](docs/development/README.md) for the workflow layout,
software definitions and tests. The [entry point](main.nf) and
[default configuration](nextflow.config) define the command-line interface.
