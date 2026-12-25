# PlasmidSolver documentation

[Project home](../README.md) · [简体中文](README.zh-CN.md)

PlasmidSolver takes reads or assemblies from a samplesheet and reports candidate
plasmid contigs. Start with the type of data you have, or go straight to the
files from a completed run.

## Getting started

**Preview the figures** · [Draw five figures with simulated data](guides/figures.md#try-the-example)
using the Python plotting environment.

1. [Install and configure PlasmidSolver](getting-started/installation.md). Check the Nextflow profile and set paths to local resources.
2. [Run your first analysis](getting-started/quickstart.md). Write a samplesheet for paired reads or assemblies, launch the workflow and find the report.
3. [Read the results](guides/interpretation.md). Verify the candidate count for one sample and follow a contig into the shared abundance table.

## Guides

| I want to… | Read |
| --- | --- |
| Use Docker locally | [Choose a launcher and task images](getting-started/installation.md#docker) |
| Choose between reads and existing assemblies | [Workflow and platform support](guides/workflow.md) |
| Use ONT, HiFi or hybrid input | [Samplesheet columns by platform](getting-started/quickstart.md#samplesheet-columns) |
| Understand why a contig was selected | [Candidate tiers](guides/interpretation.md#candidate-tiers) |
| Check which binning tools support my input | [Optional plasmid binning](guides/workflow.md#optional-plasmid-binning) |
| Compare a feature across samples | [From contig to shared feature](guides/interpretation.md#from-contig-to-shared-feature) |
| Read or export a statistical plot | [Report figures and downloads](guides/figures.md) |
| Check sample assignments across batches | [Review completed batches](guides/batches.md) |
| Explain an empty or missing output | [Missing results](guides/interpretation.md#missing-results) |

## Reference

- [Parameters](reference/parameters.md) lists defaults, accepted values and dependencies by task.
- [Output files](reference/outputs.md) maps directories, table columns and status values to the questions they answer.
- [Figure reference](reference/figures.md) lists plot inputs, companion tables and display limits.
- [Resource template](getting-started/resources.example.config) lists the paths for the default run.

## Development

Use the [developer guide](development/README.md) to locate a module, check its
software environment or choose the appropriate test suite. See [Docker builds and verification](../containers/README.md)
for image tags, CI checks and release rules.
