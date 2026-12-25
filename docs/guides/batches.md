# Review completed batches

[Documentation](../README.md) / Guides · [简体中文](batches.zh-CN.md)

Each run has a separate output directory. Keep its configuration, software versions and sample sheet private.
Use synthetic identifiers when reporting problems. Before combining tables, check the units, reference definitions and identifier scope in each batch.

## Verify the summary

1. Check sample counts and group assignments in each run's `report/report_data.json`. Use the [output reference](../reference/outputs.md) to confirm which steps ran.
2. Reconcile reported counts with [individual outputs](interpretation.md#verify-the-candidate-count). Distinguish skipped steps from completed steps with empty results.
3. Use both batch and sample identifiers when matching records. Keep the mapping between real identifiers and aliases separate.

The standalone batch utility, group mappings and execution records are private.
Remove dependencies on retired PlasMAAG fields in older summaries. See the [upgrade notes](../../CHANGELOG.md#before-upgrading).
