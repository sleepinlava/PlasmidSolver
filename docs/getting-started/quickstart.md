# Run your first analysis

[Documentation](../README.md) / Getting started · [简体中文](quickstart.zh-CN.md)

Start in the repository root with the [software and resource paths](installation.md)
configured. Choose **one** of the two examples below. Each writes a new sample
sheet using tab characters. Use a fresh filename if you already have a sheet,
and replace the example paths with your own before running Nextflow.

## Paired Illumina reads

Create `samples.tsv` with one row per sample and one column per mate.

```bash
printf 'sample_id\tread1\tread2\nS1\t/data/S1_R1.fastq.gz\t/data/S1_R2.fastq.gz\n' > samples.tsv
```

Run PlasmidSolver with the Conda profile and the resource file from the installation guide.

```bash
nextflow run . -profile conda -c resources.config \
    --platform illumina --samplesheet samples.tsv --outdir results/run1
```

Open `results/run1/report/report.html`. Find `S1` in the sample summary,
then compare `consensus_plasmids` with the [consensus table](../guides/interpretation.md).
With the default settings, open `results/run1/report/figures/index.html` to
[download the figures](../guides/figures.md). This single-sample example falls
below the default minimum of three samples for diversity.

## Existing assemblies

With a FASTA for each sample, use the `assembly` column and select the
`assembly` platform. You can omit `metaphlan_db` from the default resource file.

```bash
printf 'sample_id\tassembly\nS1\t/data/S1.fasta\n' > assemblies.tsv
```

```bash
nextflow run . -profile conda -c resources.config \
    --platform assembly --samplesheet assemblies.tsv --outdir results/assembly_run
```

Open `results/assembly_run/report/report.html`. This run evaluates the supplied
contigs and skips read-based measurements. The sample count figure is still
available by default. Shared abundance tables and their plots are absent.

## Samplesheet columns

Use a TSV with a header. Each `sample_id` must be unique and match
`[A-Za-z0-9][A-Za-z0-9_.-]*`. Use absolute paths and leave unused fields empty.
All rows must match the same `--platform`. The optional `platform` column is a label.

| `--platform` | Columns in addition to `sample_id` |
| --- | --- |
| `illumina` | `read1` and `read2` |
| `ont` | One of `pod5`, `bam`, `long_reads` |
| `pacbio_hifi` | One of `bam`, `long_reads` |
| `hybrid` | `read1` and `read2`, plus one of `pod5`, `bam`, `long_reads` for ONT |
| `assembly` | `assembly` |

- **Long reads** use the first populated field in the order shown. `pod5` points to a directory and `long_reads` points to FASTQ.
- **Groups** belong in `group` for group comparisons. List every sample in its own row.
- **Host reference** can vary by sample. A nonempty `host_reference` takes precedence over the global `--host_reference`.

The [example TSV](../../assets/samplesheet_example.tsv) illustrates the
[column schema (Chinese)](../../assets/samplesheet_schema.md) across platforms.
Copy only the rows for your chosen platform into a run sheet.

## Resume an interrupted run

Keep the launch directory's `.nextflow/` cache and the task work directory
(`work/` by default). Repeat the original command with `-resume` to
[reuse eligible tasks](https://docs.seqera.io/nextflow/cache-and-resume).
Use a separate `--outdir` for an independent run.

**Next** · [Read the results](../guides/interpretation.md) · [Check parameter defaults](../reference/parameters.md)
