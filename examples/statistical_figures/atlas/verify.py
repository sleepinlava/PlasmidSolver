"""Verify the delivery, including offline assets, PDF links, and numerical summaries."""

import base64
import csv
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image
from pypdf import PdfReader
from scipy.stats import false_discovery_control


def tab(name):
    with open(name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def read(name):
    return json.loads(Path(name).read_text())


def array(rows, key):
    return np.array([float(r[key]) for r in rows])


def check_vector(path):
    p = PdfReader(path).pages[0]
    assert not len(p.images)
    assert "<image" not in path.with_suffix(".svg").read_text()
    with Image.open(path.with_suffix(".png")) as im:
        assert im.mode == "RGB" and all(abs(i - 600) < 0.1 for i in im.info["dpi"])
        assert (
            max(
                abs(im.size[j] - v * 600 / 72)
                for j, v in enumerate([float(p.mediabox.width), float(p.mediabox.height)])
            )
            < 1.1
        )
        im.verify()


book = read("catalogue.json")
refs = read("references.json")
assert len(book) == 23 and len(tab("source/panel_index.tsv")) == 92
report = tab("checks/exports.tsv")
assert len(report) == 35 and sum(r["width_mm"] == "89.0" for r in report) == 12
html = Path("index.html").read_text()
gallery = json.loads(
    re.search(r'<script type="application/json" id="data">(.*?)</script>', html).group(1)
)
assert len(gallery["previous"]) in (0, 17)
for fid, value in gallery["previous"].items():
    assert base64.b64decode(value) == Path("previous/" + fid[1:] + ".png").read_bytes()
assert gallery["book"] == book and gallery["refs"] == refs
assert set(gallery["imgs"]) == {r["figure"] for r in report}
for r in report:
    k = r["figure"]
    path = Path("figures" if len(k) == 3 else "single") / (k + ".pdf")
    check_vector(path)
    with Image.open(io.BytesIO(base64.b64decode(gallery["imgs"][k]))) as im:
        assert im.width == (1512 if len(k) == 3 else 900)
        im.verify()
assert all(Path(s).is_file() for values in gallery["files"].values() for s in values)
doc = PdfReader("output/pdf/Atlas.pdf")
assert len(doc.pages) == len(doc.outline) == 25


def internal(idx):
    return [
        r.get_object()["/Dest"][0].idnum
        for r in doc.pages[idx]["/Annots"]
        if "/Dest" in r.get_object()
    ]


def external(idx):
    return [
        r.get_object()["/A"]["/URI"] for r in doc.pages[idx]["/Annots"] if "/A" in r.get_object()
    ]


assert internal(0) == [p.indirect_reference.idnum for p in doc.pages[1:]]
assert external(24) == [r[2] for r in refs.values()]
for idx in range(1, 25):
    p = doc.pages[idx]
    assert internal(idx) == [doc.pages[0].indirect_reference.idnum]
    if idx < 24:
        assert book[idx - 1]["title"] in p.extract_text()
        assert external(idx) == [refs[k][2] for k in book[idx - 1]["refs"]]
print(
    "Verified 35 triplets, 35 embedded previews, 92 panel IDs, 25 pages, 48 internal PDF links, and all reference/data targets."
)
validation = read("data/tables/validation.json")
assert all(
    hashlib.sha256((Path("data") / name).read_bytes()).hexdigest() == expected
    for name, expected in validation["input_sha256"].items()
)
s = tab("data/samples.tsv")
ids = [r["sample_id"] for r in s]
raw = tab("data/tables/plasmid_abundance.tsv")
M = {(r["sample_id"], r["plasmid_id"]): float(r["coverage"]) for r in raw}
feat = sorted({k[1] for k in M})
X = np.array([r["group"] == "X" for r in s])
assert len(M) == len(raw) == 2880 and X.sum() == 12
A = np.array([[M[i, j] for j in feat] for i in ids])
D = A > 0
calls = {(r["sample_id"], r["mock_feature"]) for r in tab("data/mock_calls.tsv")}
L = np.array([[(i, f) in calls for f in feat] for i in ids])
assert (
    L.sum()
    == sum(v["consensus_plasmids"] for v in read("data/report/report_data.json")["samples"])
    == 1274
)
assert not (L & ~D).any()
acc = tab("source/F18_accumulation.tsv")
cut = tab("source/F18_retention.tsv")
for mode, arr in [("shared", D), ("local", L)]:
    rows = [r for r in acc if r["scope"] == mode]
    assert len(rows) == 24 and np.all(np.diff(array(rows, "mean")) >= -1e-10)
    assert float(rows[-1]["mean"]) == arr.any(0).sum()
    assert np.allclose(np.cumsum(array(rows, "mean_gain")), array(rows, "mean"))
    assert all(
        int(r[mode]) == np.count_nonzero(arr.mean(0) * 100 + 1e-9 >= int(r["minimum_pct"]))
        for r in cut
    )
ranks = tab("source/F19_ranks.tsv")
P = A / A.sum(1)[:, None]
for k, ind in [("X", X), ("Y", ~X)]:
    v = np.sort(P[ind].mean(0))[::-1] * 100
    np.testing.assert_allclose(array(ranks, k + "_pct"), v)
    np.testing.assert_allclose(array(ranks, "cumulative_" + k + "_pct"), v.cumsum())
ef = tab("source/F20_effects.tsv")
loo = tab("source/F20_leave_one_out.tsv")
assert len(ef) == 20 and len(loo) == 24
for r in ef:
    vals = array(loo, r["feature"])
    assert int(r["valid_resamples"]) == 5000
    assert (
        float(r["loo_min"]) == min(vals)
        and float(r["loo_max"]) == max(vals)
        and float(r["ci_low"]) < float(r["ci_high"])
    )
tests = tab("source/F21_tests.tsv")
np.testing.assert_allclose(false_discovery_control(array(tests, "p")), array(tests, "q"))
for r in tests[::2]:
    null = array(tab("source/F21_null_" + r["metric"] + ".tsv"), "pseudo_F")
    assert len(null) == 4999 and np.isclose(
        (1 + (null >= float(r["F"])).sum()) / 5000, float(r["p"])
    )
heat = tab("source/F22_heatmap.tsv")
assert {v["feature"] for v in heat} == {feat[j] for j in np.log2(1 + A).var(0).argsort()[-30:]}
for v in heat:
    t = np.log2(1 + A[:, feat.index(v["feature"])])
    np.testing.assert_allclose([float(v[i]) for i in ids], (t - t.mean()) / t.std(ddof=1))
match = tab("source/F23_match.tsv")
assert np.all(array(match, "difference") == D.sum(1) - L.sum(1))
for key, tol in [("correlation", 0), ("covariance", 0.00010001)]:
    rows = tab("data/12_network/" + key + ".tsv")
    mat = np.array([[float(r[f]) for f in feat] for r in rows])
    assert np.max(abs(mat - mat.T)) <= tol
print(
    "Verified 2,880 simulated rows, local total, accumulation, rank profiles, 5,000 valid replicates per CI, leave-one-out ranges, permutation P and BH q, heatmap order and paired differences."
)
