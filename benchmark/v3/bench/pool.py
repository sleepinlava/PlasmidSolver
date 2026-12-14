#!/usr/bin/env python3
"""Pool per-sample V3 benchmark metrics and emit a compact report."""

import csv
import json
import math
import os
from pathlib import Path

ROOT = Path(os.environ.get("V3_ROOT", Path(__file__).resolve().parents[1]))
SAMPLES = [f"GUT{i:02d}" for i in range(7, 12)]
ARMS = [
    "G", "G+X", "ALL-majority", "ALL-intersection", "ALL-weighted-legacy",
    "ALL-weighted-equal", "LOO-plasme", "LOO-plasx", "LOO-platon",
]
TOOLS = ("genomad", "plasme", "plasx", "platon")
COUNT_FIELDS = ("TP", "FP", "FN", "TN")
NUM_FIELDS = ("precision", "recall", "F1", "MCC", "FPR", "virus_FPR")
STRATA = ("all", "lt1kb", "1-3kb", "3-10kb", "ge10kb")


def num(value, cast):
    if value in ("NA", "", "None", None):
        return None
    return cast(value)


def read_tsv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_tsv(path, rows, fields):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ratio(a, b):
    return a / b if b else None


def metrics(counts):
    tp, fp, fn, tn = (counts[x] for x in COUNT_FIELDS)
    den = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    return dict(
        TP=tp, FP=fp, FN=fn, TN=tn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        F1=ratio(2 * tp, 2 * tp + fp + fn),
        MCC=(tp * tn - fp * fn) / math.sqrt(den) if den else None,
        FPR=ratio(fp, fp + tn),
    )


def fmt(value):
    if value is None:
        return "NA"
    if isinstance(value, float):
        return f"{value:.4f}"
    return value


def main():
    sample_rows = []
    pooled = {}
    keys = []
    for sample in SAMPLES:
        samp = ROOT / sample
        manifest = json.loads((samp / "manifest.json").read_text())
        assembly = json.loads((samp / "bench/assembly.json").read_text())
        truth = json.loads((ROOT / "bench/blastdb" / f"truth.{sample}.json").read_text())
        sample_rows.append(
            dict(
                sample=sample,
                read_pairs=manifest["total_pairs"],
                read_bases=manifest["total_pairs"] * 300,
                plasmid_pairs=manifest["plasmid_pairs"],
                duplicate_templates=manifest["duplicate_templates"],
                random_pairs=manifest["random_pairs"],
                biological_background_pairs=manifest["background_pairs"] - manifest["random_pairs"],
                contigs=assembly["contigs"],
                contig_bases=assembly["bases"],
                truth_plasmid=truth["truth_counts"].get("plasmid", 0),
                truth_chromosome=truth["truth_counts"].get("chromosome", 0),
                truth_virus=truth["truth_counts"].get("virus", 0),
                truth_ambiguous=truth["truth_counts"].get("ambiguous", 0),
                truth_unknown=truth["truth_counts"].get("unknown", 0),
            )
        )
        for arm_dir in sorted((samp / "bench/eval").iterdir()):
            for row in read_tsv(arm_dir / "metrics.tsv"):
                if row["arm"] in TOOLS and arm_dir.name != "ALL-majority":
                    continue
                key = (arm_dir.name, row["arm"], row["stratum"], row["weighting"])
                if key not in pooled:
                    pooled[key] = dict(counts={x: 0 for x in COUNT_FIELDS},
                                       samples=0, valid=True, input_contigs=0)
                bucket = pooled[key]
                counts = {x: num(row[x], int) for x in COUNT_FIELDS}
                if row["status"] != "complete" or any(v is None for v in counts.values()):
                    bucket["valid"] = False
                    continue
                for x in COUNT_FIELDS:
                    bucket["counts"][x] += counts[x]
                bucket["input_contigs"] += int(row["input_contigs"] or 0)
                bucket["samples"] += 1
    write_tsv(
        ROOT / "bench/sample_summary.tsv",
        sample_rows,
        list(sample_rows[0]),
    )

    out_rows = []
    for (replay, arm, stratum, weighting), bucket in sorted(pooled.items()):
        valid = bucket["valid"] and bucket["samples"] == len(SAMPLES)
        m = metrics(bucket["counts"]) if valid else {k: None for k in COUNT_FIELDS}
        out_rows.append(
            dict(
                replay_arm=replay,
                arm=arm,
                stratum=stratum,
                weighting=weighting,
                status="complete" if valid else "incomplete",
                samples=bucket["samples"],
                input_contigs=bucket["input_contigs"],
                **{k: fmt(v) for k, v in m.items()},
            )
        )
    write_tsv(ROOT / "bench/pooled_metrics.tsv", out_rows, list(out_rows[0]))

    index = {(r["replay_arm"], r["arm"], r["stratum"], r["weighting"]): r for r in out_rows}

    def row(label, replay, arm, weighting):
        r = index[(replay, arm, "all", weighting)] if arm != "consensus" else index[(replay, "consensus", "all", weighting)]
        return dict(
            arm=label,
            weighting=weighting,
            **{f: r[f] for f in ("TP", "FP", "FN", "TN", "precision", "recall", "F1", "MCC", "FPR")},
        )

    comparison = []
    for tool in TOOLS:
        for weighting in ("contig", "bp"):
            comparison.append(row(f"single-{tool}", "ALL-majority", tool, weighting))
    for arm in ARMS:
        for weighting in ("contig", "bp"):
            comparison.append(row(arm, arm, "consensus", weighting))
    write_tsv(
        ROOT / "bench/comparison.tsv",
        comparison,
        ["arm", "weighting", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "MCC", "FPR"],
    )

    def table(rows, fields):
        lines = ["| " + " | ".join(fields) + " |", "|" + "---|" * len(fields)]
        for r in rows:
            lines.append("| " + " | ".join(str(r[f]) for f in fields) + " |")
        return "\n".join(lines)

    totals = {k: sum(int(r[k]) for r in sample_rows) for k in
              ("read_pairs", "read_bases", "plasmid_pairs", "contigs", "contig_bases",
               "truth_plasmid", "truth_chromosome", "truth_virus", "truth_ambiguous", "truth_unknown")}
    overview_fields = ["sample", "read_pairs", "plasmid_pairs", "contigs", "contig_bases",
                       "truth_plasmid", "truth_chromosome", "truth_virus", "truth_ambiguous", "truth_unknown"]
    report = [
        "# AutoPlasm V3 肠道模拟宏基因组 benchmark",
        "",
        "面板与读段参数见 `params.json` 和 `panel.json`；5 个样本各 16,666,667 对 PE150。",
        "contig 真值由 BLAST 比对锁定面板（含 3 个背景参考）确定；ambig/unknown 不计入二分类指标，",
        "crAssphage 片段的 virus 假阳性单独记录。",
        "",
        "## 数据与组装",
        "",
        table(sample_rows, overview_fields),
        "",
        f"合计 {totals['read_pairs']:,} 对、{totals['read_bases']:,} bp；"
        f"contig {totals['contigs']:,} 条 / {totals['contig_bases']:,} bp。",
        "",
        "## 汇总检测指标（all contigs）",
        "",
        table(
            [r for r in comparison if r["weighting"] == "contig"],
            ["arm", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "MCC", "FPR"],
        ),
        "",
        "bp 加权版本：",
        "",
        table(
            [r for r in comparison if r["weighting"] == "bp"],
            ["arm", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "MCC", "FPR"],
        ),
        "",
        "## 文件",
        "",
        "- `pooled_metrics.tsv`：按 arm、contig 长度分层和加权方式的汇总指标",
        "- `comparison.tsv`：单工具与共识 arm 的 all-contig 对比",
        "- `sample_summary.tsv`：每样本读段、组装和真值统计",
    ]
    (ROOT / "bench/report.md").write_text("\n".join(report) + "\n")
    print(f"pooled {len(out_rows)} rows; report at {ROOT / 'bench/report.md'}")


if __name__ == "__main__":
    main()
