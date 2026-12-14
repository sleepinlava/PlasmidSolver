#!/usr/bin/env python3
"""Aggregate published PRJNA664754 batches into cohort-level analysis tables.

The script reads only published pipeline outputs. A batch is considered
complete when both ``report/report_data.json`` and ``10_abundance/`` exist,
which is the same success contract used by the cohort controller.

Consensus candidates are taken from ``plasmid_call == 'plasmid'``. With the
tiered consensus method this includes tiers A, B and C; the candidate table
keeps ``candidate_tier``, ``plasme_evidence``, ``plasme_source_score`` and
``tier_c_threshold`` so downstream tables can be stratified by evidence tier.

Outputs (all TSV unless noted):
  candidates.tsv, sample_qc.tsv, validation.tsv, amr_hits.tsv,
  plasmidfinder_hits.tsv, integron_summary.tsv, is_hits.tsv,
  mob_recon_typing.tsv, mob_recon_contigs.tsv, gtdb_mag_classification.tsv,
  binning_summary.tsv, diversity_metrics.tsv, sample_manifest.tsv,
  candidate_md5.tsv, plasmaag_per_sample.tsv, plasmaag_overlap_summary.json,
  summary.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

KNOWN_BATCHES = [
    "ca01", "az01", "cp01", "lv01", "cp02", "az02", "cp03", "lv02", "az03",
    "cp04", "az04", "ca02", "lv03", "cp05", "lv04", "ca03", "az05", "az06",
    "ca04", "lv05", "cp06", "ca05", "lv06", "ca06", "az07", "ca07", "cp07",
    "lv07", "ca08", "az08", "lv08",
]
ARMS = {
    "az": "Azithromycin",
    "ca": "Cefpodoxime with Azithromycin",
    "cp": "Cefpodoxime",
    "lv": "Levofloxacin",
}


def read_tsv(path: Path, comment: bool = False) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as handle:
        lines = (line for line in handle if not comment or not line.startswith("#"))
        return list(csv.DictReader(lines, delimiter="\t"))


def write_tsv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter="\t",
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def complete_batches(results: Path) -> tuple[list[str], list[str]]:
    done, missing = [], []
    for batch in KNOWN_BATCHES:
        base = results / batch
        if (base / "report/report_data.json").is_file() and (base / "10_abundance").is_dir():
            done.append(batch)
        else:
            missing.append(batch)
    return done, missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path("/data3/Group7/guobingkang"))
    parser.add_argument("--results", type=Path,
                        default=Path("/data3/Group7/guobingkang/results/PRJNA664754"))
    parser.add_argument("--sheets", type=Path,
                        default=Path("/data3/Group7/guobingkang/data/meta_gut/cohort/PRJNA664754/samplesheets_arm"))
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--batches", default="auto",
                        help="'auto' requires all 31 completed batches; or a comma-separated list")
    parser.add_argument("--allow-partial", action="store_true",
                        help="with --batches auto, analyze the completed subset instead of failing")
    args = parser.parse_args()

    results = args.results
    if args.batches == "auto":
        batches, missing = complete_batches(results)
        if missing and not args.allow_partial:
            print("incomplete batches: " + " ".join(missing), file=sys.stderr)
            print("all 31 batches must be complete; pass --allow-partial for a subset",
                  file=sys.stderr)
            return 2
        if not batches:
            print("no completed batches found", file=sys.stderr)
            return 2
    else:
        batches = [b.strip() for b in args.batches.split(",") if b.strip()]
        unknown = [b for b in batches if b not in KNOWN_BATCHES]
        if unknown:
            print("unknown batches: " + " ".join(unknown), file=sys.stderr)
            return 2
        incomplete = [b for b in batches
                      if not (results / b / "report/report_data.json").is_file()
                      or not (results / b / "10_abundance").is_dir()]
        if incomplete:
            print("incomplete batches: " + " ".join(incomplete), file=sys.stderr)
            return 2

    out = args.outdir
    out.mkdir(parents=True, exist_ok=False)

    samples = []
    for batch in batches:
        arm = ARMS[batch[:2]]
        for row in read_tsv(args.sheets / f"{batch[:2]}_{batch[2:]}.tsv"):
            samples.append({"batch": batch, "arm": arm, "sample_id": row["sample_id"]})

    candidates, amr, plasmidfinder, integrons, insertion_sequences = [], [], [], [], []
    mob_recon, gtdb, qc, diversity, validation, binning = [], [], [], [], [], []

    for item in samples:
        batch, arm, sample = item["batch"], item["arm"], item["sample_id"]
        base = results / batch
        common = {"batch": batch, "arm": arm, "sample_id": sample}

        structures = {r["plasmid_id"]: r for r in read_tsv(
            base / "04_plasmid_detection/structure" / f"{sample}.plasmid_structure.tsv")}
        mob = {r["sample_id"]: r for r in read_tsv(
            base / "06_plasmid_typing/mob_typer" / f"{sample}.mob_typer.txt")}
        selected = []
        consensus_path = base / "04_plasmid_detection/consensus" / f"{sample}.plasmid_consensus.tsv"
        if not consensus_path.is_file():
            print(f"missing consensus: {consensus_path}", file=sys.stderr)
            return 2
        with consensus_path.open(newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                if row["plasmid_call"] != "plasmid":
                    continue
                selected.append(row)
                structure = structures.get(row["contig_id"], {})
                typing = mob.get(row["contig_id"], {})
                candidates.append({
                    **common,
                    "contig_id": row["contig_id"],
                    "length_bp": row["length"],
                    "gc_content": row["gc_content"],
                    "support_count": row["plasmid_count"],
                    "supporting_tools": row["supporting_tools"],
                    "conflicting_tools": row["conflicting_tools"],
                    "evidence_status": row["evidence_status"],
                    "unknown_tools": row["unknown_tools"],
                    "candidate_tier": row.get("candidate_tier", ""),
                    "plasme_evidence": row.get("plasme_evidence", ""),
                    "plasme_source_score": row.get("plasme_source_score", ""),
                    "tier_c_threshold": row.get("tier_c_threshold", ""),
                    "circular_candidate": structure.get("is_circular", ""),
                    "topology_status": structure.get("topology_status", ""),
                    "topology_evidence": structure.get("topology_evidence", ""),
                    "mob_num_contigs": typing.get("num_contigs", ""),
                    "rep_types": typing.get("rep_type(s)", ""),
                    "relaxase_types": typing.get("relaxase_type(s)", ""),
                    "mpf_type": typing.get("mpf_type", ""),
                    "predicted_mobility": typing.get("predicted_mobility", ""),
                    "primary_cluster_id": typing.get("primary_cluster_id", ""),
                    "mash_nearest_neighbor": typing.get("mash_nearest_neighbor", ""),
                    "mash_neighbor_distance": typing.get("mash_neighbor_distance", ""),
                    "mash_neighbor_identification": typing.get("mash_neighbor_identification", ""),
                    "mob_host_range_rank": typing.get("predicted_host_range_overall_rank", ""),
                    "mob_host_range_name": typing.get("predicted_host_range_overall_name", ""),
                    "observed_host_range_rank": typing.get("observed_host_range_ncbi_rank", ""),
                    "observed_host_range_name": typing.get("observed_host_range_ncbi_name", ""),
                })

        report_path = base / "report/report_data.json"
        if not report_path.is_file():
            print(f"missing report data: {report_path}", file=sys.stderr)
            return 2
        report = json.loads(report_path.read_text())
        report_entry = next((r for r in report["samples"] if r["sample_id"] == sample), None)
        if report_entry is None:
            print(f"missing report sample entry: {report_path}:{sample}", file=sys.stderr)
            return 2
        report_count = report_entry["consensus_plasmids"]
        validation.append({**common, "consensus_selected": len(selected),
                           "report_candidates": report_count,
                           "match": len(selected) == report_count,
                           "consensus_method": sorted({r["consensus_method"] for r in selected}),
                           "active_tools": sorted({r["active_tools"] for r in selected})})

        for row in read_tsv(base / "08_annotation/amrfinderplus" / f"{sample}.amrfinder.tsv"):
            if row.get("Type") != "AMR":
                continue
            amr.append({**common, "source": "AMRFinderPlus",
                        "contig_id": row.get("Contig id", ""),
                        "gene": row.get("Element symbol", ""),
                        "drug_class": row.get("Class", ""),
                        "subclass": row.get("Subclass", ""),
                        "mechanism": row.get("Element name", ""),
                        "cutoff": row.get("Method", ""),
                        "identity": row.get("% Identity to reference", ""),
                        "coverage": row.get("% Coverage of reference", "")})

        for row in read_tsv(base / "08_annotation/rgi" / f"{sample}.rgi.txt"):
            if row.get("Cut_Off") not in {"Perfect", "Strict"}:
                continue
            amr.append({**common, "source": "RGI", "contig_id": row.get("Contig", ""),
                        "gene": row.get("Best_Hit_ARO", ""),
                        "drug_class": row.get("Drug Class", ""),
                        "subclass": row.get("AMR Gene Family", ""),
                        "mechanism": row.get("Resistance Mechanism", ""),
                        "cutoff": row.get("Cut_Off", ""),
                        "identity": row.get("Best_Identities", ""),
                        "coverage": row.get("Percentage Length of Reference Sequence", "")})

        for row in read_tsv(base / "06_plasmid_typing/plasmidfinder" / f"{sample}.plasmidfinder.tsv"):
            plasmidfinder.append({**common, "contig_id": row.get("Contig", ""),
                                  "plasmid": row.get("Plasmid", ""),
                                  "identity": row.get("Identity", ""),
                                  "query_template_length": row.get("Query / Template length", ""),
                                  "accession": row.get("Accession number", "")})

        for row in read_tsv(base / "08_annotation/integronfinder" /
                            f"Results_Integron_Finder_{sample}.plasmid_contigs" /
                            f"{sample}.plasmid_contigs.summary", comment=True):
            if any(row.get(key, "0") not in {"0", ""} for key in ("CALIN", "complete", "In0")):
                integrons.append({**common, **row})

        for row in read_tsv(base / "08_annotation/isescan" /
                            f"{sample}.isescan_out" / f"{sample}.plasmid_contigs.fasta.tsv"):
            insertion_sequences.append({**common, "contig_id": row.get("seqID", ""),
                                        "family": row.get("family", ""),
                                        "cluster": row.get("cluster", ""),
                                        "type": row.get("type", ""),
                                        "is_begin": row.get("isBegin", ""),
                                        "is_end": row.get("isEnd", ""),
                                        "evalue": row.get("E-value", "")})

        fastp_path = base / "01_qc/fastp" / f"{sample}.fastp.json"
        host_log_path = base / "01_qc/host_removal/bowtie2" / f"{sample}.host.bowtie2.log"
        quast_path = base / "03_assembly_qc/quast" / f"{sample}.quast_report.tsv"
        if not fastp_path.is_file():
            print(f"missing fastp: {fastp_path}", file=sys.stderr)
            return 2
        fastp = json.loads(fastp_path.read_text())["summary"]
        host_log = host_log_path.read_text() if host_log_path.is_file() else ""
        match = re.search(r"([0-9.]+)% overall alignment rate", host_log)
        quast = {}
        if quast_path.is_file():
            with quast_path.open() as handle:
                for line in handle:
                    parts = line.rstrip("\n").split("\t")
                    if len(parts) >= 2:
                        quast[parts[0]] = parts[1]
        qc.append({**common,
                   "reads_before": fastp["before_filtering"]["total_reads"],
                   "reads_after": fastp["after_filtering"]["total_reads"],
                   "q30_after": fastp["after_filtering"]["q30_rate"],
                   "host_alignment_percent": match.group(1) if match else "",
                   "assembly_contigs": quast.get("# contigs", ""),
                   "assembly_total_length": quast.get("Total length", ""),
                   "assembly_n50": quast.get("N50", ""),
                   "assembly_largest_contig": quast.get("Largest contig", "")})

        for row in read_tsv(base / "11_diversity/candidate_plasmid_contigs/diversity_metrics.tsv"):
            if row.get("sample_id") == sample:
                diversity.append({**common, "metric": row.get("metric", ""),
                                  "value": row.get("value", ""),
                                  "measurement": row.get("measurement", ""),
                                  "feature_unit": row.get("feature_unit", "")})

        for row in read_tsv(base / "07_host_prediction/mag/gtdbtk" / sample /
                            f"{sample}.bac120.summary.tsv"):
            gtdb.append({**common, "mag_id": row.get("user_genome", ""),
                         "classification": row.get("classification", ""),
                         "fastani_reference": row.get("fastani_reference", ""),
                         "fastani_ani": row.get("fastani_ani", ""),
                         "fastani_af": row.get("fastani_af", ""),
                         "classification_method": row.get("classification_method", ""),
                         "warnings": row.get("warnings", "")})

    for batch in batches:
        base = results / batch
        units = 0
        contigs = 0
        mobility = Counter()
        for path in (base / "05_plasmid_binning/mob_recon").glob("*/results/mobtyper_results.txt"):
            sample = path.parts[-3]
            for row in read_tsv(path):
                units += 1
                contigs += int(row.get("num_contigs") or 0)
                mobility[row.get("predicted_mobility", "")] += 1
                mob_recon.append({"batch": batch, "arm": ARMS[batch[:2]],
                                  "sample_id": sample, **row})
        native = list((base / "05_plasmid_binning/plasmaag").glob("*.plasmaag/native_results"))
        counts = Counter()
        if native:
            for kind in ("candidate_plasmids", "candidate_virus", "candidate_genomes"):
                counts[kind] = len(list((native[0] / kind).glob("*.fna")))
        binning.append({"batch": batch, "arm": ARMS[batch[:2]],
                        "mob_recon_units": units, "mob_recon_contigs": contigs,
                        "mob_recon_mobilizable": mobility["mobilizable"],
                        "mob_recon_conjugative": mobility["conjugative"],
                        "mob_recon_non_mobilizable": mobility["non-mobilizable"],
                        "plasmaag_candidate_plasmids": counts["candidate_plasmids"],
                        "plasmaag_candidate_virus": counts["candidate_virus"],
                        "plasmaag_candidate_genomes": counts["candidate_genomes"]})

    write_tsv(out / "candidates.tsv", candidates,
              list(candidates[0]) if candidates else ["batch", "arm", "sample_id", "contig_id"])
    write_tsv(out / "amr_hits.tsv", amr,
              ["batch", "arm", "sample_id", "source", "contig_id", "gene", "drug_class",
               "subclass", "mechanism", "cutoff", "identity", "coverage"])
    write_tsv(out / "plasmidfinder_hits.tsv", plasmidfinder,
              ["batch", "arm", "sample_id", "contig_id", "plasmid", "identity",
               "query_template_length", "accession"])
    write_tsv(out / "integron_summary.tsv", integrons,
              ["batch", "arm", "sample_id", "ID_replicon", "CALIN", "complete", "In0",
               "topology", "size"])
    write_tsv(out / "is_hits.tsv", insertion_sequences,
              ["batch", "arm", "sample_id", "contig_id", "family", "cluster", "type",
               "is_begin", "is_end", "evalue"])
    write_tsv(out / "mob_recon_typing.tsv", mob_recon,
              list(mob_recon[0]) if mob_recon else ["batch"])
    write_tsv(out / "gtdb_mag_classification.tsv", gtdb,
              ["batch", "arm", "sample_id", "mag_id", "classification", "fastani_reference",
               "fastani_ani", "fastani_af", "classification_method", "warnings"])
    write_tsv(out / "sample_qc.tsv", qc,
              list(qc[0]) if qc else ["batch", "arm", "sample_id"])
    write_tsv(out / "diversity_metrics.tsv", diversity,
              list(diversity[0]) if diversity else ["batch", "arm", "sample_id"])
    write_tsv(out / "validation.tsv", validation,
              list(validation[0]) if validation else ["batch", "arm", "sample_id"])
    write_tsv(out / "binning_summary.tsv", binning,
              list(binning[0]) if binning else ["batch"])
    write_tsv(out / "sample_manifest.tsv", samples, ["batch", "arm", "sample_id"])

    # ---- candidate-level follow-up tables (formerly a separate add-on) ----
    strict = {(r["sample_id"], r["contig_id"]) for r in candidates}
    by_batch = defaultdict(list)
    for row in candidates:
        by_batch[row["batch"]].append(row["sample_id"])

    md5_rows, recon_rows = [], []
    for batch in batches:
        for sample in sorted(set(by_batch[batch])):
            base = results / batch
            for row in read_tsv(base / "06_plasmid_typing/mob_typer" / f"{sample}.mob_typer.txt"):
                md5_rows.append({"batch": batch, "sample_id": sample,
                                 "contig_id": row["sample_id"], "md5": row["md5"]})
            for row in read_tsv(base / "05_plasmid_binning/mob_recon" / sample /
                                "results/contig_report.txt"):
                recon_rows.append({"batch": batch, "sample_id": sample, **row})
    write_tsv(out / "candidate_md5.tsv", md5_rows,
              ["batch", "sample_id", "contig_id", "md5"])
    write_tsv(out / "mob_recon_contigs.tsv", recon_rows,
              ["batch", "sample_id", "contig_id", "molecule_type", "primary_cluster_id",
               "size", "md5", "circularity_status", "predicted_mobility", "filtering_reason"])

    plasmaag = Counter()
    per_sample = defaultdict(Counter)
    for batch in batches:
        native_dirs = list((results / batch / "05_plasmid_binning/plasmaag").glob(
            "*.plasmaag/native_results"))
        if not native_dirs:
            continue
        native = native_dirs[0]
        sample_map = json.loads((native.parent / "sample-map.json").read_text())
        prefix_to_sample = {s["tool_contig_prefix"]: s["meta"]["id"] for s in sample_map["samples"]}
        clusters = defaultdict(list)
        for row in read_tsv(native / "candidate_plasmids.tsv"):
            clusters[row["clustername"]].append(row["contigname"])
        for cluster, members in clusters.items():
            prefix = cluster[:3]
            sample = prefix_to_sample[prefix]
            original = []
            for name in members:
                match = re.fullmatch(re.escape(prefix) + r"(.+)_len=(\d+)", name)
                if not match:
                    raise ValueError("Unexpected PlasMAAG contig name: " + name)
                original.append((match.group(1), int(match.group(2))))
            plasmaag["bins"] += 1
            plasmaag["member_contigs"] += len(members)
            plasmaag["single_contig_bins"] += len(members) == 1
            plasmaag["multi_contig_bins"] += len(members) > 1
            per_sample[sample]["bins"] += 1
            per_sample[sample]["member_contigs"] += len(members)
            overlap = {(sample, contig) in strict for contig, _length in original}
            if any(overlap):
                plasmaag["bins_with_consensus_contig"] += 1
                per_sample[sample]["bins_with_consensus_contig"] += 1
            plasmaag["consensus_contigs_recovered"] += sum(overlap)
            per_sample[sample]["consensus_contigs_recovered"] += sum(overlap)
            length = sum(length for _contig, length in original)
            plasmaag["total_length_bp"] += length
            plasmaag["bins_ge_5kb"] += length >= 5000
            plasmaag["bins_ge_10kb"] += length >= 10000
            plasmaag["max_bin_length_bp"] = max(plasmaag["max_bin_length_bp"], length)
    plasmaag["strict_consensus_contigs"] = len(strict)
    plasmaag["strict_contigs_missing_from_plasmaag"] = (
        len(strict) - plasmaag["consensus_contigs_recovered"])
    write_tsv(out / "plasmaag_per_sample.tsv",
              [{"sample_id": sample, **counts} for sample, counts in sorted(per_sample.items())],
              ["sample_id", "bins", "member_contigs", "bins_with_consensus_contig",
               "consensus_contigs_recovered"])
    (out / "plasmaag_overlap_summary.json").write_text(
        json.dumps(dict(plasmaag), indent=2) + "\n")

    tiers = Counter(r.get("candidate_tier", "") for r in candidates)
    methods = Counter(m for r in validation for m in r["consensus_method"])
    summary = {
        "batches": batches,
        "samples": len(samples),
        "candidate_contigs": len(candidates),
        "candidate_tiers": dict(tiers),
        "consensus_methods": dict(methods),
        "amr_hits": len(amr),
        "plasmidfinder_hits": len(plasmidfinder),
        "integron_replicons": len(integrons),
        "is_hits": len(insertion_sequences),
        "mob_recon_units": len(mob_recon),
        "gtdb_mag_records": len(gtdb),
        "validation_mismatches": sum(not r["match"] for r in validation),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"output": str(out), "samples": len(samples),
                      "candidates": len(candidates), "candidate_tiers": dict(tiers),
                      "validation_mismatches": summary["validation_mismatches"]},
                     indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
