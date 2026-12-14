"""Export only metadata from the archived panel and the NCBI project table."""

import csv
import json
from pathlib import Path

base = Path(__file__).resolve().parent
original = base.parents[1] / "results/gut_v3_seed/original"
rows = []
for name, info in json.loads((original / "panel_manifest.json").read_text()).items():
    report = (original / name / "assembly_report.txt").read_text()
    fields = dict(
        line[2:].split(":", 1)
        for line in report.splitlines()
        if line.startswith("# ") and ":" in line
    )
    fields = {k: v.strip() for k, v in fields.items()}
    assert fields["RefSeq assembly accession"] == info["accession"]
    rows.append(
        {
            "role": "original",
            "assembly": info["accession"],
            "species": " ".join(fields["Organism name"].split()[:2]),
            "strain": fields.get("Infraspecific name", "").removeprefix("strain="),
            "assembly_name": fields["Assembly name"],
            "biosample": fields["BioSample"],
            "project": fields["BioProject"],
            "plasmids_verified": info["plasmid_records"],
            "project_sequences": "",
            "source": info["source_url"],
        }
    )
for r in csv.DictReader((base / "new.tsv").open(), delimiter="\t"):
    rows.append(
        {
            **r,
            "project": "PRJEB124963",
            "source": "https://www.ncbi.nlm.nih.gov/datasets/genome/"
            + r["assembly"]
            + "/",
        }
    )
assert (
    len({r["biosample"] for r in rows})
    == len(rows)
    == len({r["assembly"] for r in rows})
)
for group, subset in [("strains", rows[:120]), ("reserve", rows[120:])]:
    print(group, len(subset), len({r["species"] for r in subset}))
    with (base / (group + ".tsv")).open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(subset)
