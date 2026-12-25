"""Build a file:// gallery with embedded previews. No network needed."""

import base64
import json
from pathlib import Path


def read(name):
    return json.loads(Path(name).read_text())


book = read("catalogue.json")
refs = read("references.json")
imgs = read("tmp/images.json")
previous = {
    "F" + f.stem: base64.b64encode(f.read_bytes()).decode("ascii")
    for f in Path("previous").glob("*.png")
}
assert len(previous) in (0, 17)
files = {}
for p in book:
    n = p["no"]
    k = f"F{n:02}"
    a = Path(f"data/series/{n:02}.json")
    paths = [a] if a.is_file() else []
    paths += sorted(Path("source").glob(k + "_*.tsv"))
    if n in {5, 18, 23}:
        paths.append(Path("data/mock_calls.tsv"))
    if n == 13:
        paths.append(Path("data/11_diversity/candidate_plasmid_contigs/diversity_metrics.tsv"))
    if n == 14:
        paths.append(Path("data/11_diversity/candidate_plasmid_contigs/bray_curtis_matrix.tsv"))
    if n in {15, 20}:
        paths.append(Path("data/11_diversity/candidate_plasmid_contigs/differential_abundance.tsv"))
    if n == 15:
        paths.append(Path("data/11_diversity/differential_plasmids.tsv"))
    if n == 16:
        paths.extend(Path("data/12_network/" + a + ".tsv") for a in ["correlation", "covariance"])
    if n in {4, 5, 17}:
        paths.append(Path("data/report/report_data.json"))
    if n >= 12 and n != 17:
        paths.append(Path("data/tables/plasmid_abundance.tsv"))
    assert paths and all(a.is_file() for a in paths)
    files[k] = [str(a) for a in paths]
    for name in [k] + [v["single"] for v in p["panels"] if "single" in v]:
        assert name in imgs and all(
            (Path("single" if name != k else "figures") / (name + "." + ext)).is_file()
            for ext in ["svg", "pdf", "png"]
        )
assert len(imgs) == 35
data = json.dumps(
    {"book": book, "refs": refs, "imgs": imgs, "files": files, "previous": previous},
    ensure_ascii=False,
    separators=(",", ":"),
).replace("</", "<\\/")
Path("index.html").write_text(
    Path(__file__).with_name("gallery.template.html").read_text().replace("__DATA__", data)
)
print("Gallery:", len(imgs), "images,", len(files), "sets of data links")
