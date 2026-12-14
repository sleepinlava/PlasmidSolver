"""Archive the actual V1 sources and V1/V2 design records, without following result symlinks."""

import hashlib
import json
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2]
panel = (
    root
    / "meta_gut/benchmark/autoplasm_majority_benchmark_bundle/benchmark/data/gut_genomes"
)
dest = root / "results/gut_v3_seed"
dest.mkdir(exist_ok=False)
for name, meta in json.loads((panel / "panel_manifest.json").read_text()).items():
    for file, key in [
        ("source_genomic.fna.gz", "genomic_fna"),
        ("assembly_report.txt", "assembly_report"),
        ("hybrid_ref.fa.gz", "hybrid_ref"),
    ]:
        if (
            hashlib.sha256((panel / name / file).read_bytes()).hexdigest()
            != meta[key + "_sha256"]
        ):
            raise ValueError(name + "/" + file)
shutil.copytree(panel, dest / "original")
for i in range(1, 7):
    label = f"GUT{i:02d}"
    folder = (
        panel.parent / "mock_metagenome" if i <= 3 else root / "results/gut_v2"
    ) / label
    target = dest / label
    target.mkdir()
    for path in [
        folder / "composition.tsv",
        folder / "manifest.json",
        *folder.glob("design_manifest.json"),
        *folder.glob("read_counts.tsv"),
    ]:
        shutil.copy2(path, target)
for file in ["replicons.tsv", "qc.tsv"]:
    shutil.copy2(root / "results/gut_v2" / file, dest / file)
shutil.copy2(root / "benchmark/gut_v2.py", dest / "gut_v2.py")
with (dest / "SHA256SUMS").open("w") as f:
    for p in sorted(dest.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS":
            print(
                hashlib.sha256(p.read_bytes()).hexdigest(),
                " " + str(p.relative_to(dest)),
                file=f,
            )
