"""Generate a read-level V3 fixture from the locked panel and check paired FASTQ files."""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

from source import CONFIG, cluster_only, fasta, sha

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gut_v2 import allocate, simulate

PAIRS = CONFIG["pairs"]
BG_RATES = CONFIG["biological_fractions"]


def check(dest, total):
    with (
        gzip.open(dest / "reads/R1.fastq.gz") as a,
        gzip.open(dest / "reads/R2.fastq.gz") as b,
    ):
        for i in range(1, total + 1):
            prefix = f"@{dest.name}.{i}".encode()
            for f, suffix in ((a, b"/1\n"), (b, b"/2\n")):
                if (
                    f.readline() != prefix + suffix
                    or len(f.readline()) != 151
                    or f.readline() != b"+\n"
                    or len(f.readline()) != 151
                ):
                    raise ValueError(f"bad pair {i}")
        if a.read(1) or b.read(1):
            raise ValueError("trailing data")


def run(root, index, total=PAIRS):
    cluster_only(root)
    if not (root / "READY").exists() or index not in range(1, 6):
        raise ValueError("missing reference lock or invalid sample")
    dest = root / f"GUT{index + 6:02d}"
    dest.mkdir()
    seed = CONFIG["sample_seeds"][dest.name]
    panel = json.loads((root / "panel.json").read_text())
    genomes = {}
    niches = {}
    for row in panel["panel"]:
        gid = row["id"]
        seqs = {
            k: np.frombuffer(s, dtype="u1")
            for k, s in fasta((root / "genomes" / (gid + ".fa")).read_bytes())
        }
        genomes[gid] = (row["species"], seqs)
        niches[gid] = "genus-selected reference"
    bg = {k: round(v * total) for k, v in BG_RATES.items()}
    budget = total - round(CONFIG["random_fraction"] * total) - sum(bg.values())
    weights = np.random.default_rng(seed + 100).lognormal(
        0, CONFIG["lognormal_sigma"], len(genomes)
    )
    counts = dict(zip(genomes, allocate(weights, budget)))
    for key in bg:
        [(acc, seq)] = fasta((root / "raw" / (key + ".fa")).read_bytes())
        genomes[key] = (acc, {key: np.frombuffer(seq, dtype="u1")})
        niches[key] = "background"
    simulate(
        dest,
        genomes,
        seed,
        total,
        CONFIG["random_fraction"],
        CONFIG["duplicate_rate"],
        CONFIG["lognormal_sigma"],
        fixed_counts={**counts, **bg},
        niches=niches,
    )
    manifest = dest / "manifest.json"
    meta = json.loads(manifest.read_text())
    meta.update(
        simulator="gut_v3_numpy",
        strains=list(counts),
        biological_background_pairs=bg,
        panel=panel["summary"],
        source_lock_sha256=sha(root / "sources.sha256"),
        read_bases=total * 300,
    )
    meta["random_pairs"] = meta.pop("background_pairs")
    meta["background_pairs"] = sum(bg.values()) + meta["random_pairs"]
    manifest.write_text(json.dumps(meta, indent=2) + "\n")
    check(dest, total)
    (dest / "QC_PASS").touch()


if __name__ == "__main__":
    run(Path.cwd(), int(sys.argv[1]))
