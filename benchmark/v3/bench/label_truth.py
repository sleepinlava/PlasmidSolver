"""Label assembled contigs against the locked V3 panel plus declared backgrounds.

Each contig is labelled by its best BLAST hit (alignment length x identity).
Hits within 99% of the best score that span more than one class make the contig
ambiguous. Background references are included so reads from human mtDNA, the
crAssphage control and yeast chrI are not silently called bacterial chromosome.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

BG_KIND = {"human_mt": "unknown", "crAssphage": "virus", "yeast_chrI": "unknown"}
BG_LABEL = {"human_mt": "human_mt", "crAssphage": "crAssphage", "yeast_chrI": "yeast_chrI"}


def fasta_headers(path):
    with open(path) as f:
        for line in f:
            if line.startswith(">"):
                yield line[1:].split()[0]


def contig_lengths(path):
    lengths = {}
    name = None
    with open(path) as f:
        for line in f:
            if line.startswith(">"):
                name = line[1:].split()[0]
                if name in lengths:
                    raise ValueError(f"duplicate contig id: {name}")
                lengths[name] = 0
            else:
                lengths[name] += len(line.strip())
    return lengths


def reference_kinds(panel_path, raw):
    kinds = {}
    for row in json.loads(Path(panel_path).read_text())["panel"]:
        for record in row["records"]:
            kinds[record["record"]] = (
                "plasmid" if record["kind"] == "Plasmid" else "chromosome"
            )
    for label, kind in BG_KIND.items():
        for header in fasta_headers(raw / (label + ".fa")):
            kinds[header] = kind
    return kinds


def build_reference(cache, genomes, panel_path, raw):
    """Concatenate panel replicons and backgrounds once; return FASTA path."""
    import fcntl

    cache = Path(cache)
    target = cache / "v3_reference.fa"
    manifest = cache / "v3_reference.sha256"
    if target.is_file() and manifest.is_file():
        return target, manifest
    cache.mkdir(parents=True, exist_ok=True)
    with (cache / "v3_reference.fa.lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        if target.is_file() and manifest.is_file():
            return target, manifest
        tmp = cache / f"v3_reference.fa.tmp.{os.getpid()}"
        with tmp.open("wb") as out:
            for fasta in sorted(Path(genomes).glob("*.fa")):
                out.write(fasta.read_bytes())
            for label in BG_KIND:
                path = Path(raw) / (label + ".fa")
                if not path.is_file():
                    raise SystemExit(f"missing background reference: {path}")
                out.write(path.read_bytes())
        os.replace(tmp, target)
    # reference identity is the panel lock plus declared background files
    import hashlib

    digest = hashlib.sha256()
    for path in [Path(panel_path), *[Path(raw) / (x + ".fa") for x in BG_KIND]]:
        digest.update(path.read_bytes())
    manifest.write_text(digest.hexdigest() + "\n")
    return target, manifest


def label(contigs, truth, blast_tsv, kinds, sample):
    lengths = contig_lengths(contigs)
    hits = {}
    with open(blast_tsv) as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) < 7:
                continue
            q, s, aln, pid, qcov = p[0], p[2], int(p[4]), float(p[5]), int(p[6])
            hits.setdefault(q, []).append((aln * pid, s, aln, pid, qcov))
    rows = []
    for q in sorted(lengths):
        hs = sorted(hits.get(q, []), reverse=True)
        if not hs:
            rows.append(
                dict(
                    sample_id=sample,
                    contig_id=q,
                    length=lengths[q],
                    truth="unknown",
                    truth_strict_99_95="unknown",
                    subject="NA",
                    aln_len=0,
                    pident="NA",
                    qcovhsp=0,
                )
            )
            continue
        score, subject, aln, pid, qcov = hs[0]
        classes = {kinds.get(s, "unknown") for sc, s, _, _, _ in hs if sc >= 0.99 * score}
        lab = kinds.get(subject, "unknown")
        confident = pid >= 80 and qcov >= 80
        if not confident or len(classes) > 1:
            label_ = "ambiguous"
        else:
            label_ = lab
        strict = (
            lab
            if confident and pid >= 99 and qcov >= 95 and len(classes) == 1
            else "ambiguous"
        )
        rows.append(
            dict(
                sample_id=sample,
                contig_id=q,
                length=lengths[q],
                truth=label_,
                truth_strict_99_95=strict,
                subject=subject,
                aln_len=aln,
                pident=pid,
                qcovhsp=qcov,
            )
        )
    fields = list(rows[0]) if rows else None
    if rows:
        with open(truth, "w", newline="") as f:
            import csv

            writer = csv.DictWriter(f, fieldnames=fields, delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sample", required=True)
    p.add_argument("--contigs", type=Path, required=True)
    p.add_argument("--genomes", type=Path, required=True)
    p.add_argument("--panel", type=Path, required=True)
    p.add_argument("--raw", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--blastn", type=Path, required=True)
    p.add_argument("--threads", type=int, default=8)
    a = p.parse_args()

    cache = a.cache.resolve()
    reference, ref_manifest = build_reference(cache, a.genomes, a.panel, a.raw)
    # -subject avoids BLAST's mmap of a database on this NFS mount, which fails
    # with "Database memory map file error" when several tasks share it.
    kinds = reference_kinds(a.panel, a.raw)
    work = cache / f"blast.{a.sample}.tsv"
    cmd = [
        str(a.blastn),
        # Closed-reference truth: reads come from these exact replicons, so
        # megablast is sufficient and markedly faster than traditional blastn.
        "-task",
        "megablast",
        "-dust",
        "no",
        "-perc_identity",
        "80",
        "-evalue",
        "1E-20",
        "-culling_limit",
        "1",
        "-max_target_seqs",
        "1000",
        "-num_threads",
        str(a.threads),
        "-outfmt",
        "6 qseqid qlen sseqid slen length pident qcovhsp",
        "-subject",
        str(reference),
        "-query",
        str(a.contigs.resolve()),
    ]
    start = time.monotonic()
    with work.open("w") as out, a.log.open("ab") as log:
        log.write((" ".join(map(str, cmd)) + "\n").encode())
        proc = subprocess.run(cmd, stdout=out, stderr=log)
    seconds = round(time.monotonic() - start, 1)
    if proc.returncode:
        raise SystemExit(f"blastn failed ({proc.returncode}); see {a.log}")
    rows = label(a.contigs, a.out, work, kinds, a.sample)
    counts = {}
    for row in rows:
        counts[row["truth"]] = counts.get(row["truth"], 0) + 1
    summary = {
        "sample": a.sample,
        "contigs": len(rows),
        "bases": sum(row["length"] for row in rows),
        "truth_counts": counts,
        "blast_seconds": seconds,
        "reference_sha256": ref_manifest.read_text().strip(),
    }
    (a.cache / f"truth.{a.sample}.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    sys.exit(main())
