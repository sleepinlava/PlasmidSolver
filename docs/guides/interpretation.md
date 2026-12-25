# Interpret a PlasmidSolver report

[Documentation](../README.md) / Guides · [简体中文](interpretation.zh-CN.md)

Open **`report/report.html`** under your output directory. It summarizes the
analysis by sample. The similarly named `pipeline_info/report.html` describes
Nextflow task execution and resource use.

In **Statistical figures**, the sample summary follows report order.
For numbered labels, look up the sample ID in `report/figures/samples.tsv`.
The [paired plot](figures.md#compare-local-and-shared-counts) compares the
two different counts you can trace below.

## Verify the candidate count

Suppose `consensus_plasmids` in the HTML report is 3 for `S1`. Open
`04_plasmid_detection/consensus/S1.plasmid_consensus.tsv` and check
`plasmid_call`. The example below shows selected columns from an illustrative
four-contig assembly.

| `contig_id` | `plasmid_count` | `candidate_tier` | `plasmid_call` |
| --- | ---: | --- | --- |
| c1 | 3 | A | plasmid |
| c2 | 2 | B | plasmid |
| c3 | 1 | C | plasmid |
| c4 | 2 | not_selected | not_selected |

Three rows have `plasmid_call = plasmid`. These are the three records in
`S1.plasmid_contigs.fasta`. The column `plasmid_count` counts supporting
tools **for one contig**. Summing it would count votes.

## Candidate tiers

The default `tiered` method records every input contig. Each gets one label.
For example, c2 above has support from PLASMe and one other tool. The two
tools supporting c4 do not include PLASMe.

| `candidate_tier` | Evidence under the default four-tool configuration |
| --- | --- |
| `A` | At least three tools support the call. |
| `B` | Exactly two tools support the call, including PLASMe. |
| `C` | PLASMe alone supports the call with Transformer evidence and a valid source score at or above the length-specific cutoff. |
| `not_selected` | No selection rule applies. |

For tier C, compare `plasme_source_score` to `tier_c_threshold`. Defaults are
0.975 below 1,000 bp and 0.997 at or above 1,000 bp. Check `plasme_evidence`
as well. BLASTn-only evidence, missing scores and scores outside the finite
range [0, 1] cannot qualify. Tiers A and B use binary calls.

The cutoffs were chosen on the simulated gut_v3 panel. They do not give
calibrated probabilities. Candidate status, circularity and predicted host
associations each describe separate evidence. None alone establishes a
complete plasmid or a confirmed host.

### When the requested method differs from the result

Compare `requested_method` with `consensus_method`. A request for `tiered`
uses strict majority with two or three configured tools, and `single_tool`
with geNomad alone. For two tools, both must support a strict majority.

Check `active_tools`, `unknown_tools` and `evidence_status` before interpreting
a disagreement. A configured tool with no call contributes no positive vote
and stays in the denominator. A missing positive-list entry is unknown.
The legacy `combined_prediction` field mirrors the tiered decision in tiered
mode and records strict majority in other modes. Use **`plasmid_call`** for
the final decision in every mode.

## From contig to shared feature

For read-based runs, follow the ID through the [shared catalogue](../reference/outputs.md#shared-abundance).

1. Find the pair `S1`, `c2` in `10_abundance/shared_reference/catalogue/sources.tsv`. Record its `feature_id`.
2. Look up the same ID in `features.tsv`. Exact matches and reverse complements share one ID. A candidate in any source sample puts that feature in the candidate subset.
3. Find that ID in the `plasmid_id` column of `tables/plasmid_abundance.tsv`. Compare its rows by `sample_id`.

If sample S2 contains the same sequence under another name, the catalogue
still has one feature. The abundance table has a row for each sample,
including measured zeros. A sample can therefore have zero local candidates
and still contribute measurements for candidates seen elsewhere.

## Missing results

| What you see | What to check |
| --- | --- |
| Empty candidate FASTA | Check `plasmid_call` and the sample count. Zero selections can be valid. Downstream tasks that require candidates then have no input. |
| A table exists but its plot is missing | Check [plotting settings and gallery notes](figures.md#if-a-figure-is-missing). |
| A section marked **No output recorded** (`not_observed` in JSON) | Inspect `report/report_inputs.json` and the [workflow](workflow.md). The manifest contains no output record for that section. |
| No abundance table | Check the platform. `assembly` provides no reads. For a read-based run, review `tables/sample_states.tsv` and the Nextflow log. |
| No diversity or network output | Check the enabled options and [sample requirements](../reference/parameters.md#cohort-statistics). A step skipped before launch has no status file. |
| A Bray–Curtis distance of `NA` | Check the zero-total sample list in `diversity_status.json`. Distances involving those samples are undefined. |

**Reference** · [Output files](../reference/outputs.md) · [Consensus settings](../reference/parameters.md#candidate-selection)
