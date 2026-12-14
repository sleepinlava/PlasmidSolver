"""Check the default expanded panel and stream both FASTQ mates to EOF."""

import csv
import gzip
import hashlib
import json
import sys
from pathlib import Path


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def check(root, name):
    sample = root / name
    meta = json.loads((sample / "manifest.json").read_text())
    composition = rows(sample / "composition.tsv")
    counts = rows(sample / "read_counts.tsv")
    total = meta["total_pairs"]
    strains = [int(x["actual_read_pairs"]) for x in composition if x["species"]]
    plasmids = [int(x["pairs"]) for x in counts if "__pl" in x["record"]]
    if (
        len(strains) != 36
        or len(plasmids) != 96
        or sum(plasmids) != meta["plasmid_pairs"]
    ):
        raise ValueError(f"{name}: panel mismatch")
    if (
        sum(strains) + meta["background_pairs"] != total
        or sum(int(x["pairs"]) for x in counts) != total
    ):
        raise ValueError(f"{name}: inconsistent counts")
    with (
        gzip.open(sample / "reads/R1.fastq.gz") as a,
        gzip.open(sample / "reads/R2.fastq.gz") as b,
    ):
        for i in range(1, total + 1):
            prefix = f"@{name}.{i}".encode()
            for stream, suffix in ((a, b"/1\n"), (b, b"/2\n")):
                if (
                    stream.readline() != prefix + suffix
                    or len(stream.readline()) != 151
                    or stream.readline() != b"+\n"
                    or len(stream.readline()) != 151
                ):
                    raise ValueError(f"{name}: bad read at {i}")
        if a.read(1) or b.read(1):
            raise ValueError(f"{name}: extra reads")
    return {
        "sample": name,
        "pairs": total,
        "strains_observed": sum(n > 0 for n in strains),
        "plasmids_observed": sum(n > 0 for n in plasmids),
        "plasmid_pairs": sum(plasmids),
        "background_pairs": meta["background_pairs"],
        "duplicate_templates": meta["duplicate_templates"],
        "min_strain_pct": round(100 * min(strains) / total, 4),
        "max_strain_pct": round(100 * max(strains) / total, 4),
        "strains_under_1pct": sum(n < total * 0.01 for n in strains),
        "base_errors": sum(int(x["base_errors"]) for x in counts),
    }


def main(root):
    records = rows(root / "replicons.tsv")
    observed = {}
    for fasta in (root / "genomes").glob("*.fa"):
        for record in fasta.read_bytes().split(b">")[1:]:
            header, seq = record.split(b"\n", 1)
            observed[header.decode()] = hashlib.sha256(
                seq.replace(b"\n", b"")
            ).hexdigest()
    if len(observed) != 132 or observed != {r["record"]: r["sha256"] for r in records}:
        raise ValueError("reference hash mismatch")
    results = []
    for name in ("GUT04", "GUT05", "GUT06"):
        result = check(root, name)
        results.append(result)
        print(result, flush=True)
    with (root / "qc.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(results)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
