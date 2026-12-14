"""Build a versioned RefSeq and GenBank panel for computational benchmarking only."""

import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import socket
import time
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "params.json").read_text())
CATALOG = "https://www.ncbi.nlm.nih.gov/bioproject/1523597"


def cluster_only(root):
    if not (
        os.getenv("JOB_ID")
        and os.getenv("SGE_ROOT")
        and socket.gethostname().split(".")[0] != "icloudmmc"
        and root.resolve().is_relative_to("/data3/Group7/guobingkang")
    ):
        raise SystemExit(
            "Only run in an icloudmmc SGE compute job under the project account"
        )


BG = {
    "human_mt": "NC_012920.1",
    "crAssphage": "JQ995537.1",
    "yeast_chrI": "NC_001133.9",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(url, path):
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".part")
        for attempt in range(4):
            try:
                time.sleep(0.5 + attempt * 3)
                with (
                    urllib.request.urlopen(url, timeout=120) as response,
                    tmp.open("wb") as out,
                ):
                    shutil.copyfileobj(response, out)
                    if response.headers.get("Content-Length") and out.tell() != int(
                        response.headers["Content-Length"]
                    ):
                        raise OSError("short download")
                tmp.replace(path)
                break
            except OSError:
                if attempt == 3:
                    raise
    return path


def fasta(data):
    for part in data.split(b">")[1:]:
        title, *lines = part.splitlines()
        seq = b"".join(lines).upper()
        if not seq:
            raise ValueError(title)
        yield title.split()[0].decode(), seq


def candidates():
    for filename in ("strains.tsv", "reserve.tsv"):
        with (HERE / filename).open() as f:
            for row in csv.DictReader(f, delimiter="\t"):
                yield {**row, "id": row["assembly"]}


def directory(acc, raw):
    digits = acc[4:13]
    root = (
        "https://ftp.ncbi.nlm.nih.gov/genomes/all/GCA/"
        + "/".join([digits[:3], digits[3:6], digits[6:]])
        + "/"
    )
    index = fetch(root, raw / acc / "directory.html")
    matches = re.findall(r'href="(' + re.escape(acc) + r'_[^"/]+)/"', index.read_text())
    if len(matches) != 1:
        raise ValueError(f"cannot resolve versioned directory: {acc}")
    return root + matches[0]


def acquire(row, raw):
    folder = raw / row["id"]
    prefix = row["url"] + "/" + row["url"].split("/")[-1]
    sums = fetch(row["url"] + "/md5checksums.txt", folder / "md5checksums.txt")
    md5 = {
        line.split()[-1].lstrip("./"): line.split()[0]
        for line in sums.read_text().splitlines()
        if line.strip()
    }
    for suffix, dest in [
        ("_assembly_report.txt", "assembly_report.txt"),
        ("_genomic.fna.gz", "source_genomic.fna.gz"),
    ]:
        url = prefix + suffix
        path = fetch(url, folder / dest)
        if hashlib.md5(path.read_bytes()).hexdigest() != md5[url.split("/")[-1]]:
            raise ValueError(f"checksum mismatch: {url}")
    return folder


def inspect_genome(folder, row):
    report = (folder / "assembly_report.txt").read_text()
    if row["id"] not in report or row["biosample"] not in report:
        raise ValueError(f"assembly or BioSample mismatch: {row['id']}")
    records = {}
    for line in report.splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        if fields[3] not in ("Chromosome", "Plasmid"):
            return []
        records[fields[4] if row["id"].startswith("GCA") else fields[6]] = (
            fields[3],
            int(fields[8]),
        )
    with gzip.open(folder / "source_genomic.fna.gz", "rb") as f:
        seqs = list(fasta(f.read()))
    if {acc for acc, _ in seqs} != set(records) or any(
        records[acc][1] != len(seq) for acc, seq in seqs
    ):
        raise ValueError(folder)
    # A V3 fragment is 270 +/- 27 bp; records shorter than one read (150 bp)
    # cannot be simulated. Keep the assembly and record the dropped replicon.
    kept, dropped = [], []
    for acc, seq in seqs:
        if len(seq) < 150 or set(seq) - set(b"ACGTNRYWSKMBDHV"):
            dropped.append({"accession": acc, "bp": len(seq)})
            continue
        kept.append((acc, records[acc][0], seq))
    if not kept:
        raise ValueError(folder)
    row["dropped_records"] = dropped
    return kept


def build(root):
    cluster_only(root)
    if (root / "READY").exists():
        raise SystemExit("panel already locked")
    raw = root / "raw"
    raw.mkdir(exist_ok=True)
    refs = root / "genomes"
    refs.mkdir(exist_ok=True)
    original = root / "seed/original"
    old = {
        v["accession"]: (original / k, v)
        for k, v in json.loads((original / "panel_manifest.json").read_text()).items()
    }
    panel = []
    hashes = set()
    species = set()
    unique = set()
    plasmids = 0
    rejected = {}
    for row in candidates():
        acc = row["id"]
        if (
            row["role"] == "reserve"
            and len(panel) >= CONFIG["target_assemblies"]
            and len(unique) >= CONFIG["min_distinct_plasmid_sequences"]
        ):
            break
        if acc in old:
            folder = old[acc][0]
            row["url"] = row["source"].rsplit("/", 1)[0]
        else:
            row["url"] = directory(acc, raw)
            folder = acquire(row, raw)
        seqs = inspect_genome(folder, row)
        npl = sum(kind == "Plasmid" for _, kind, _ in seqs)
        if (
            not seqs
            or npl == len(seqs)
            or plasmids + npl > CONFIG["max_plasmid_records"]
        ):
            rejected[acc] = "ambiguous assignment, missing chromosome or plasmid cap"
            continue
        chrom = hashlib.sha256(
            b"".join(seq for _, kind, seq in seqs if kind == "Chromosome")
        ).hexdigest()
        if chrom in hashes:
            rejected[acc] = "duplicate chromosome"
            continue
        hashes.add(chrom)
        info = []
        counts = Counter()
        with (refs / (acc + ".fa")).open("wb") as out:
            for name, kind, seq in seqs:
                counts[kind] += 1
                key = (
                    acc + ("__pl" if kind == "Plasmid" else "__chr") + str(counts[kind])
                )
                out.write(b">" + key.encode() + b"\n" + seq + b"\n")
                info.append(
                    {
                        "record": key,
                        "accession": name,
                        "kind": kind,
                        "bp": len(seq),
                        "sha256": hashlib.sha256(seq).hexdigest(),
                    }
                )
        panel.append({**row, "folder": str(folder.relative_to(root)), "records": info})
        species.add(row["species"])
        unique.update(x["sha256"] for x in info if x["kind"] == "Plasmid")
        plasmids += npl
    if not set(old).issubset({p["id"] for p in panel}):
        raise ValueError("original references missing")
    stats = {
        "assemblies": len(panel),
        "species_names": len(species),
        "plasmid_records": plasmids,
        "unique_plasmid_sequences": len(unique),
    }
    print(stats, flush=True)
    (root / "panel.json").write_text(
        json.dumps(
            {
                "catalog": CATALOG,
                "summary": stats,
                "panel": panel,
                "rejected": rejected,
            },
            indent=2,
        )
    )
    if not (
        CONFIG["target_assemblies"] <= len(panel) <= 200
        and len(species) >= CONFIG["min_species_names"]
        and len(unique) >= CONFIG["min_distinct_plasmid_sequences"]
        and plasmids <= CONFIG["max_plasmid_records"]
    ):
        raise ValueError("V3 panel requirements not met")
    sources = {}
    for label, acc in BG.items():
        url = f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=nuccore&id={acc}&rettype=fasta&retmode=text"
        path = fetch(url, raw / (label + ".fa"))
        [(found, seq)] = fasta(path.read_bytes())
        if found != acc:
            raise ValueError(found)
        sources[label] = {"url": url, "accession": acc, "bp": len(seq)}
    (root / "background.json").write_text(json.dumps(sources, indent=2))
    with (root / "sources.sha256").open("w") as f:
        for path in sorted(
            [
                *raw.rglob("*"),
                root / "seed/SHA256SUMS",
                *HERE.glob("*.tsv"),
                HERE / "params.json",
                *HERE.glob("*.py"),
                HERE.parent / "gut_v2.py",
                *refs.glob("*.fa"),
                root / "panel.json",
                root / "background.json",
            ]
        ):
            if path.is_file():
                print(sha(path), " " + str(path.relative_to(root)), file=f)
    (root / "READY").touch()


if __name__ == "__main__":
    build(Path.cwd())
