"""Deterministic paired-end stress fixtures for the local gut benchmark."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PANEL = (
    ROOT
    / "meta_gut/benchmark/autoplasm_majority_benchmark_bundle/benchmark/data/gut_genomes"
)
BASES = np.frombuffer(b"ACGT", dtype="u1")
READ = 150
SEEDS = {"GUT04": 20261215, "GUT05": 20261216, "GUT06": 20261218}


def table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def panel(source, out):
    manifest = json.loads((source / "panel_manifest.json").read_text())
    genomes, records = {}, []
    for parent, meta in sorted(manifest.items()):
        with gzip.open(source / parent / "hybrid_ref.fa.gz", "rb") as f:
            entries = f.read().split(b">")[1:]
        original = {}
        for entry in entries:
            header, *lines = entry.splitlines()
            suffix = header.split()[0].decode().removeprefix(parent)
            if not suffix.startswith(("__chr", "__pl")) or suffix in original:
                raise ValueError(header)
            original[suffix] = b"".join(lines).upper()
        for tag, divergence in [("", 0), ("_simA", 0.003), ("_simB", 0.012)]:
            gid = parent + tag
            seqs = {}
            with (out / (gid + ".fa")).open("wb") as f:
                for suffix, original_seq in original.items():
                    plasmid = suffix.startswith("__pl")
                    if tag == "_simB" and plasmid:
                        continue
                    ident = gid + suffix
                    seq = np.frombuffer(original_seq, dtype="u1").copy()
                    rng = np.random.default_rng(
                        int.from_bytes(
                            hashlib.sha256(ident.encode()).digest()[:8], "little"
                        )
                    )
                    n = max(1, round(len(seq) * divergence)) if divergence else 0
                    if n:
                        idx = rng.choice(
                            np.flatnonzero(np.isin(seq, BASES)), n, replace=False
                        )
                        seq[idx] = BASES[
                            (np.searchsorted(BASES, seq[idx]) + rng.integers(1, 4, n))
                            % 4
                        ]
                    seqs[ident] = seq
                    f.write(b">" + ident.encode() + b"\n")
                    raw = seq.tobytes()
                    f.write(
                        b"\n".join(raw[i : i + 80] for i in range(0, len(seq), 80))
                        + b"\n"
                    )
                    records.append(
                        {
                            "record": ident,
                            "parent": parent + suffix,
                            "accession": meta["accession"],
                            "kind": "plasmid" if plasmid else "chromosome",
                            "substitutions": n,
                            "bp": len(seq),
                            "sha256": hashlib.sha256(raw).hexdigest(),
                        }
                    )
            genomes[gid] = (meta["species"], seqs)
    table(out.parent / "replicons.tsv", records)
    return genomes


def allocate(weights, total):
    expected = np.array(weights) / sum(weights) * total
    counts = expected.astype(int)
    counts[np.argsort(counts - expected)[: total - counts.sum()]] += 1
    return counts.tolist()


def fragments(rng, seq, n):
    if seq is None:
        return BASES[rng.integers(4, size=(n, 2, READ), dtype="u1")]
    length = rng.normal(270, 27, n).round().astype(int).clip(READ, len(seq))
    start = rng.integers(len(seq) - length + 1)
    offsets = np.arange(READ)
    left = seq[start[:, None] + offsets]
    right = seq[(start + length - 1)[:, None] - offsets]
    right = right.tobytes().translate(bytes.maketrans(b"ACGT", b"TGCA"))
    pairs = np.stack([left, np.frombuffer(right, dtype="u1").reshape(n, READ)], axis=1)
    flip = rng.random(n) < 0.5
    pairs[flip] = pairs[flip, ::-1]
    return pairs


def simulate(
    dest,
    genomes,
    seed,
    total,
    background,
    duplicate,
    sigma,
    *,
    fixed_counts=None,
    niches=None,
):
    rng = np.random.default_rng(seed)
    noise = round(total * background)
    if fixed_counts is None:
        counts = allocate(rng.lognormal(0, sigma, len(genomes)), total - noise)
    else:
        counts = [fixed_counts[gid] for gid in genomes]
        if sum(counts) != total - noise or min(counts) < 0:
            raise ValueError("invalid fixed read counts")
    rows, ledger = [], []
    reads = dest / "reads"
    reads.mkdir(parents=True)
    paths = [reads / f"R{i}.fastq.gz" for i in (1, 2)]
    q = np.rint(35 - 11 * np.linspace(0, 1, READ) ** 4).astype("u1")
    prob = 10.0 ** (q.astype(float) / -10)
    tail = b"\n+\n" + (q + 33).tobytes() + b"\n"
    offset = 0
    with (
        gzip.open(paths[0], "wb", compresslevel=1) as a,
        gzip.open(paths[1], "wb", compresslevel=1) as b,
    ):
        for (gid, (species, seqs)), count in zip(
            [*genomes.items(), ("random_background", ("", {"random": None}))],
            counts + [noise],
        ):
            sizes = [len(s) if s is not None else 1 for s in seqs.values()]
            pl = sum("__pl" in k for k in seqs)
            rows.append(
                {
                    "strain": gid,
                    "genome_id": gid,
                    "species": species,
                    "niche": (niches or {}).get(
                        gid, "Human gut" if species else "synthetic noise"
                    ),
                    "n_plasmid_replicons": pl,
                    "genome_bp": sum(sizes) if species else 0,
                    "chromosome_records": len(seqs) - pl if species else 0,
                    "plasmid_records": pl,
                    "proportion": count / total,
                    "expected_read_pairs": count,
                    "actual_read_pairs": count,
                    "actual_fraction": count / total,
                    "actual_bases": count * 2 * READ,
                    "r1": paths[0],
                    "r2": paths[1],
                }
            )
            for (name, seq), num in zip(seqs.items(), allocate(sizes, count)):
                copies = errors = 0
                for start in range(0, num, 8192):
                    n = min(num - start, 8192)
                    dup = min(n - 1, round(n * duplicate)) if species else 0
                    pairs = fragments(rng, seq, n)
                    if dup:
                        pairs[-dup:] = pairs[rng.integers(n - dup, size=dup)]
                    copies += dup
                    mask = rng.random(pairs.shape, dtype="f") < prob
                    k = int(mask.sum())
                    pairs[mask] = BASES[
                        (np.searchsorted(BASES, pairs[mask]) + rng.integers(1, 4, k))
                        % 4
                    ]
                    errors += k
                    ids = [f"@{dest.name}.{offset + i + 1}".encode() for i in range(n)]
                    for mate, stream in enumerate((a, b)):
                        suffix = b"/1\n" if mate == 0 else b"/2\n"
                        stream.write(
                            b"".join(
                                h + suffix + s.tobytes() + tail
                                for h, s in zip(ids, pairs[:, mate])
                            )
                        )
                    offset += n
                ledger.append(
                    {
                        "record": name,
                        "pairs": num,
                        "duplicate_templates": copies,
                        "base_errors": errors,
                    }
                )
    assert offset == total
    table(dest / "composition.tsv", rows)
    table(dest / "read_counts.tsv", ledger)
    stats = {
        "dataset_id": dest.name,
        "stage": "reads",
        "simulator": "gut_v2_numpy",
        "numpy": np.__version__,
        "seed": seed,
        "strains": list(genomes),
        "plasmids": sum(r["plasmid_records"] for r in rows),
        "total_pairs": total,
        "background_pairs": noise,
        "duplicate_templates": sum(x["duplicate_templates"] for x in ledger),
        "plasmid_pairs": sum(x["pairs"] for x in ledger if "__pl" in x["record"]),
        "log_sigma": sigma,
        "duplicate_rate": duplicate,
        "read_length": READ,
        "fragment_mean": 270,
        "fragment_sd": 27,
        "reference": "../genomes",
        "read_order": "grouped by replicon",
    }
    (dest / "manifest.json").write_text(json.dumps(stats, indent=2) + "\n")
    print(dest.name, offset, stats["plasmids"], stats["plasmid_pairs"], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--panel", type=Path, default=PANEL)
    p.add_argument("--out", type=Path, default=ROOT / "results/gut_v2")
    p.add_argument("--pairs", type=int, default=3703704)
    p.add_argument("--background", type=float, default=0.01)
    p.add_argument("--duplicate", type=float, default=0.02)
    p.add_argument("--sigma", type=float, default=1.35)
    args = p.parse_args()
    if (
        args.pairs < 1
        or not 0 <= args.background < 1
        or not 0 <= args.duplicate < 1
        or not 0 <= args.sigma <= 5
    ):
        p.error(
            "invalid pair count, noise fraction, duplicate fraction or lognormal sigma"
        )
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out / "genomes").mkdir()
    genomes = panel(args.panel, out / "genomes")
    for name, seed in SEEDS.items():
        simulate(
            out / name,
            genomes,
            seed,
            args.pairs,
            args.background,
            args.duplicate,
            args.sigma,
        )


if __name__ == "__main__":
    main()
