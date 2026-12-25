# Workflow and platform support

[Documentation](../README.md) / Guides · [简体中文](workflow.zh-CN.md)

Choose a read platform if you want to compare abundance across samples.
Choose `assembly` if you already have contigs and want to review their
classification, structure and annotation. Both routes produce a sample report.

## How data flows

The diagram shows the main data dependencies. Dashed arrows mark inputs to
the read-based cohort analysis. Nextflow can schedule independent tasks in parallel.

```mermaid
flowchart TD
    R["Sequencing reads"] --> A["Read processing and assembly"]
    A --> C["Contigs per sample"]
    F["Existing FASTA"] --> C
    C --> Q["Assembly assessment"]
    C --> D["Candidate calls and evidence"]
    D --> T["Typing, annotation and comparison"]
    A -.-> M["Shared reference and read mapping"]
    D -.-> M
    M --> S["Abundance tables and cohort statistics"]
    Q --> H["Analysis report"]
    D --> H
    T --> H
    S --> H
```

## Platform differences

| Platform | Read processing | Assembly | Reads for shared measurements |
| --- | --- | --- | --- |
| [`illumina`](../../subworkflows/illumina.nf) | fastp, optional FastQC | MEGAHIT or metaSPAdes | Short |
| [`ont`](../../subworkflows/ont.nf) | NanoPlot and Filtlong | metaFlye, optional Medaka polishing | ONT |
| [`pacbio_hifi`](../../subworkflows/pacbio_hifi.nf) | HiFiAdapterFilt | hifiasm-meta | HiFi |
| [`hybrid`](../../subworkflows/hybrid.nf) | Short and ONT reads processed separately | OPERA-MS or hybridSPAdes | Short only |
| [`assembly`](../../subworkflows/assembly.nf) | Skipped | Supplied FASTA | None |

Dorado converts POD5 input and SAMtools converts BAM input to FASTQ.
A host reference enables host read removal before assembly. MultiQC runs by
default for Illumina, ONT and hybrid inputs. The HiFi workflow has no MultiQC step.

## Per-sample results

QUAST evaluates the assembly. [Detection](../../subworkflows/plasmid_detection.nf)
records tool predictions, combines them into calls and checks candidate
structure. The default method assigns [evidence tiers](interpretation.md#candidate-tiers).

A nonempty candidate FASTA feeds [typing and annotation](../../subworkflows/plasmid_downstream.nf).
The default tools are PlasmidFinder and MOB-typer for typing, and Bakta,
AMRFinderPlus, ISEScan and IntegronFinder for annotation.
[Sequence comparison](../../subworkflows/comparative.nf) uses MMseqs2 to
cluster candidates across samples.

## Optional plasmid binning

[`--plasmid_binning_tools`](../reference/parameters.md#other-analyses) defaults to an
empty list. Binning produces separate outputs under `05_plasmid_binning/`.
The consensus calls and shared abundance tables still use contigs.

| Tool | Input | Output directory |
| --- | --- | --- |
| MOB-recon (`mob_recon`, alias `mob_suite`) | Nonempty candidate FASTA on any platform | `mob_recon/` |
| gplas2 (`gplas2`) | GFA graph from metaSPAdes or hybridSPAdes in the same run | `gplas2/` |
| Recycler (`recycler`) | FASTG graph from the same assemblers and paired short reads | `recycler/` |

If an older run produced PlasMAAG files, you can keep them. The
[batch review guide](batches.md) explains how to compare old and current reports.

## Cohort results

Read-based runs produce two distinct views of abundance.

- [Per-sample abundance](../../subworkflows/plasmid_abundance.nf) uses that sample's own candidates.
- [Shared quantification](../../subworkflows/shared_quantification.nf) maps each sample's reads to the same reference built from all assemblies. It retains sample records even when a sample has no local candidates.

The shared reference merges exact matches and reverse complements. MMseqs2
clusters are separate comparison results. For a worked example, see
[From contig to shared feature](interpretation.md#from-contig-to-shared-feature).

Assembly-only runs skip read QC, coverage, abundance, metagenome-assembled
genome (MAG) analysis, host linking and abundance statistics. For the other
platforms, [parameters](../reference/parameters.md) control optional analyses
and sample requirements.

## Reports and figures

The report collects sample counts and outputs from enabled branches.
The [figure gallery](figures.md) uses these counts and the numerical tables
available in the same run. Turning off plotting leaves the upstream analysis
unchanged. For runs spread across multiple batches, see
[Review completed batches](batches.md).

**Next** · [Read the results](interpretation.md) · [Find a file](../reference/outputs.md)
