"""Publication-sized, editable graphics for the supplied numerical demonstration.
Use build_atlas.py to stage the numerical fixtures in a separate output directory.
"""

import csv
import json
import os
import string
import sys
from pathlib import Path

import matplotlib as mpl
import numpy as np

mpl.use("Agg")
import itertools

import matplotlib.pyplot as plt
from matplotlib import font_manager, ticker
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from matplotlib.lines import Line2D
from scipy.cluster.hierarchy import dendrogram, leaves_list, linkage
from scipy.spatial.distance import pdist, squareform

for folder in ["source", "tmp", "checks", "figures", "single"]:
    Path(folder).mkdir(exist_ok=True)


def tsv(fn):
    with open(fn, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def save(fn, keys, rows):
    with open("source/" + fn + ".tsv", "w") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(keys.split())
        w.writerows(rows)


def read(fn):
    return json.loads(Path(fn).read_text())


def col(a, k):
    return np.array([float(r[k]) for r in a])


orig = read("original.json")
sheet = tsv("data/samples.tsv")
ids = np.array([r["sample_id"] for r in sheet])
group_ids = np.array([r["group"] for r in sheet])
gx = group_ids == "X"
x = np.arange(len(ids))
tab = tsv("data/tables/plasmid_abundance.tsv")
feat = np.unique([r["plasmid_id"] for r in tab])
m = {(r["sample_id"], r["plasmid_id"]): float(r["coverage"]) for r in tab}
assert len(m) == len(tab) == len(ids) * len(feat) and (len(ids), len(feat)) == (24, 120)
A = np.array([[m[i, j] for j in feat] for i in ids])
P = A / A.sum(1)[:, None]
detected = A > 0
L = np.zeros_like(detected)
calls = tsv("data/mock_calls.tsv")
for r in calls:
    L[list(ids).index(r["sample_id"]), list(feat).index(r["mock_feature"])] = True
st = "data/11_diversity/candidate_plasmid_contigs/"
alpha = tsv(st + "diversity_metrics.tsv")
D = np.array([[float(r[s]) for s in ids] for r in tsv(st + "bray_curtis_matrix.tsv")])
assert np.max(abs(D - squareform(pdist(P, "braycurtis")))) < 5.01e-7
wt = tsv(st + "differential_abundance.tsv")
ds = tsv("data/11_diversity/differential_plasmids.tsv")
assert [r["contig_id"] for r in wt] == list(feat) and all(r["group1"] == "X" for r in wt)
wi = np.array([list(feat).index(r["plasmid_id"]) for r in ds])
fc = col(wt, "log2fc")
q = col(wt, "padj")
dfc = col(ds, "log2_fold_change")
dq = col(ds, "q_value")
assert np.all(np.isfinite(dq)) and all(r["group_a"] == "X" for r in ds)


def data(k):
    return {j: np.array(v) for j, v in read(f"data/series/{k:02d}.json").items()}


tot = data(5)["tier_counts"].sum(1)
assert np.all(tot == L.sum(1)) and (detected | ~L).all()
# Variables below define the reusable print style.
mm = 1 / 25.4
font = next(
    n
    for n in ["Arial", "Liberation Sans", "DejaVu Sans"]
    if n in {f.name for f in font_manager.fontManager.ttflist}
)
black = "#151719"
gray = "#929DA4"
pale = "#D6DEE2"
blue = "#0072B2"
red = "#D55E00"
green = "#00846D"
gold = "#E69F00"
purple = "#995788"
sky = "#64B7DC"
navy = "#203E63"
pair = [blue, red]
pal = [blue, green, red, purple, gold, gray]
tiers = [navy, "#508CB4", "#AED6E0"]
heatc = LinearSegmentedColormap.from_list(
    "sea", ["#F6F8F9", "#BBE2DE", "#4DB4AE", "#277BA0", "#1E355F"]
)
divc = LinearSegmentedColormap.from_list(
    "contrast", ["#A63B10", "#F3B58C", "#F8F8F7", "#81BFDB", "#004E80"]
)
plt.style.use(str(Path(__file__).resolve().parents[3] / "assets/plasmidsolver.mplstyle"))
mpl.rcParams["font.family"] = font
book = []
qa = []
only = set(map(int, sys.argv[1:]))


def txt(u, v, s, sz=6.5, b=False, ha="left"):
    return fig.text(
        u / W, 1 - v / H, s, va="center", ha=ha, fontsize=sz, weight="bold" if b else "normal"
    )


def figstart(k, title=None, desc=None, notes=None, refs=(), height=126, split=91.5, ratio=0.5):
    global fig, H, W, row, colsplit, num, entry, panels, rng
    rng = np.random.default_rng(3760 + k)
    num = k
    H = height
    W = 183
    row = (height - 5) * ratio
    colsplit = split
    fig = plt.figure(figsize=(W * mm, H * mm))
    panels = []
    entry = {
        "no": k,
        "title": title or orig[k - 1]["title"],
        "summary": desc or orig[k - 1]["intro"],
        "note": notes or orig[k - 1]["note"],
        "refs": list(refs),
        "height": height,
        "panels": [],
        "source": orig[k - 1]["source"] if k <= 17 else "模拟表衍生统计",
    }
    book.append(entry)
    txt(1.3, H - 2.3, "Simulated data   /   PlasmidSolver", 5.6)
    txt(W - 1.3, H - 2.3, f"Figure {k:02d}", 5.6, ha="right")


def axes(u, v, w, h):
    return fig.add_axes([u / W, 1 - (v + h) / H, w / W, h / H])


def ax(i, title, xlabel="", ylabel="", l=13, r=3, t=9, b=11, region=None, cn=None, desc=None):
    u, v, w, h = region or (
        (0 if i % 2 == 0 else colsplit),
        (0 if i < 2 else row),
        (colsplit if i % 2 == 0 else W - colsplit),
        (row if i < 2 else H - 5 - row),
    )
    txt(u + 1, v + 3.5, string.ascii_lowercase[i], 8, True)
    txt(u + 5.8, v + 3.65, title, 6.9, True)
    z = axes(u + l, v + t, w - l - r, h - b - t)
    z.set(xlabel=xlabel, ylabel=ylabel)
    panels.append((z, u, v, w, h))
    p = orig[num - 1]["panels"][i] if num <= 17 else {}
    entry["panels"].append(
        {
            "letter": string.ascii_lowercase[i],
            "name": title,
            "cn": cn or p.get("title", ""),
            "desc": desc or p.get("desc", ""),
            "tools": p.get("tools", ""),
            "mode": p.get("mode", "新增"),
        }
    )
    return z


def end():
    if only and num not in only:
        for info in entry["panels"]:
            key = f"F{num:02}" + info["letter"]
            if Path("single", key + ".pdf").exists():
                info["single"] = key
        plt.close(fig)
        return
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    f = 25.4 / fig.dpi
    issues = []
    for i, (a, u, v, w, h) in enumerate(panels):
        bb = a.get_tightbbox(renderer)
        margin = [bb.x0 * f - u, H - bb.y1 * f - v - 5.6, u + w - bb.x1 * f, bb.y0 * f - H + v + h]
        if min(margin) < -0.15:
            issues.append([i, "edges", np.round(margin, 2).tolist()])
        for axis in [a.xaxis, a.yaxis]:
            boxes = [
                x.get_window_extent(renderer)
                for x in axis.get_ticklabels()
                if x.get_text() and x.get_visible()
            ]
            if any(s.overlaps(t) for s, t in itertools.pairwise(boxes)):
                issues.append([i, "ticks", axis.axis_name])
    sizes = [
        z.get_fontsize() for z in fig.findobj(mpl.text.Text) if z.get_text() and z.get_visible()
    ]
    assert min(sizes) >= 5 and max(sizes) <= 8
    for idx, obj in enumerate(fig.texts):
        bb = obj.get_window_extent(renderer)
        if any(bb.overlaps(other.get_window_extent(renderer)) for other in fig.texts[:idx]):
            issues.append([idx, "title"])
    name = f"F{num:02}"
    print(name, issues, flush=True)
    Path("checks/" + name + ".json").write_text(
        json.dumps(
            {
                "width_mm": W,
                "height_mm": H,
                "body_min": min(sizes),
                "max_pt": max(sizes),
                "layout": issues,
            }
        )
    )
    for ext in ["pdf"] if os.environ.get("DRAFT") else ["pdf", "svg", "png"]:
        fig.savefig(
            f"figures/{name}.{ext}", dpi=600, metadata={"Title": "Simulated data | " + name}
        )
    # Reflow selected individual panels at 89 mm instead of rescaling type.
    if num in {4, 13, 14, 15, 18, 19, 20, 21, 23} and not os.environ.get("DRAFT"):
        for target in {
            4: [2],
            13: [1],
            14: [1],
            15: [0, 1],
            18: [0],
            19: [0, 2],
            20: [0],
            21: [0, 2],
            23: [0],
        }[num]:
            single(target)
    plt.close(fig)


def single(target):
    a, u, v, w, h = panels[target]
    rect = a.get_position()
    left = rect.x0 * W - u
    right = w + u - rect.x1 * W
    lower = rect.y0 * H - (H - v - h)
    upper = H - rect.y1 * H - v
    # Save and restore all artists to retain original coordinates on re-use.
    for other in fig.axes:
        other.set_visible(other is a)
    for text in fig.texts:
        text.set_visible(False)
    name = f"F{num:02}" + string.ascii_lowercase[target]
    fig.set_size_inches(89 * mm, (h + 4) * mm)
    a.set_position(
        [left / 89, (lower + 4) / (h + 4), (89 - left - right) / 89, (h - upper - lower) / (h + 4)]
    )
    title = fig.text(
        0.018,
        1 - 3.2 / (h + 4),
        entry["panels"][target]["name"],
        fontsize=6.9,
        va="center",
        weight="bold",
    )
    label = fig.text(
        0.018, 2.2 / (h + 4), "Simulated data   /   " + name, fontsize=5.6, va="center"
    )
    fig.canvas.draw()
    rr = fig.canvas.get_renderer()
    box = a.get_tightbbox(rr)
    assert (
        box.x0 >= 0
        and box.x1 <= fig.bbox.width
        and box.y0 > label.get_window_extent(rr).y1
        and box.y1 < title.get_window_extent(rr).y0
    ), name
    for ext in ["pdf", "svg", "png"]:
        fig.savefig("single/" + name + "." + ext, dpi=600)
    entry["panels"][target]["single"] = name
    a.set_position(rect)
    title.remove()
    label.remove()
    fig.set_size_inches(W * mm, H * mm)


def key(a, names, colors, markers=None, ncol=None, at=(0, 1.04)):
    handles = [
        Line2D([], [], color=c, marker=m, ls="none", ms=3.35, mew=0.35)
        if m not in ("-", "--")
        else Line2D([], [], color=c, ls=m, lw=1.1)
        for c, m in zip(colors, markers or ["s"] * len(colors))
    ]
    a.legend(
        handles,
        names,
        loc="lower left",
        ncol=ncol or len(names),
        bbox_to_anchor=at,
        handlelength=1.2,
        columnspacing=1,
        handletextpad=0.38,
        borderpad=0,
        borderaxespad=0,
    )


def groupkey(a):
    key(a, ["X", "Y"], pair, ["o", "^"])


def sample(a):
    jj = [0, 3, 6, 9, 12, 15, 18, 21, 23]
    a.set_xticks(jj, ids[jj])
    a.set_xlim(-0.65, 23.65)
    a.axvline(11.5, c=gray, lw=0.45, ls="--")


def groups(a, xv, yv):
    for mask, c, marker in zip([gx, ~gx], pair, ["o", "^"]):
        a.scatter(
            xv[mask],
            yv[mask],
            color=c,
            marker=marker,
            s=10,
            edgecolors="white",
            linewidths=0.23,
            zorder=3,
        )
    groupkey(a)


def boxes(a, arr, names, cs=None, markers=None, size=7):
    for j, v in enumerate(arr):
        c = (cs or pal)[j]
        a.boxplot(
            [v],
            positions=[j],
            widths=0.5,
            showfliers=False,
            patch_artist=True,
            medianprops={"lw": 0.8, "color": black},
            boxprops={"lw": 0.55, "facecolor": c + "18", "edgecolor": black},
            whiskerprops={"color": black, "lw": 0.5},
            capprops={"color": black, "lw": 0.5},
        )
        a.scatter(
            j + rng.uniform(-0.17, 0.17, len(v)),
            v,
            marker=markers[j] if markers else "o",
            color=c,
            edgecolors="white",
            lw=0.22,
            s=size,
            alpha=0.88,
            zorder=3,
        )
    a.set_xticks(range(len(arr)), names)
    a.margins(y=0.11)


def two(a, v):
    boxes(a, [v[gx], v[~gx]], ["X (n = 12)", "Y (n = 12)"], pair, ["o", "^"], 9)


def bars(a, names, v, cs=blue, fmt=".0f", suffix=""):
    y = np.arange(len(v))
    a.barh(y, v, height=0.58, color=cs)
    a.set_yticks(y, names)
    a.invert_yaxis()
    a.set_xlim(0, max(v) * 1.22)
    for i, z in enumerate(v):
        a.text(z + 0.019 * max(v), i, format(z, fmt) + suffix, va="center", fontsize=5.7)
    if fmt == ".0f":
        a.xaxis.set_major_locator(ticker.MaxNLocator(integer=True, nbins=5))


def stack(a, m, names, cs, pct=False):
    if pct:
        m = m / m.sum(1)[:, None] * 100
    base = np.zeros(len(m))
    for j, c in enumerate(cs):
        a.bar(x, m[:, j], bottom=base, width=0.81, color=c)
        base += m[:, j]
    sample(a)
    key(a, names, cs)
    a.set_ylim(0, 100 if pct else base.max() * 1.06)
    if pct:
        a.set_yticks([0, 25, 50, 75, 100])


def clean(a):
    for s in a.spines.values():
        s.set_visible(False)
    a.tick_params(length=0, pad=2)


def heat(
    a, m, ys=None, xs=None, lo=None, hi=None, cm=heatc, nums=False, cb=False, unit="", square=False
):
    clean(a)
    im = a.pcolormesh(
        np.arange(m.shape[1] + 1) - 0.5,
        np.arange(m.shape[0] + 1) - 0.5,
        m,
        cmap=cm,
        vmin=lo,
        vmax=hi,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
    )
    a.invert_yaxis()
    if square:
        a.set_aspect("equal")
    for func, lst in [(a.set_yticks, ys), (a.set_xticks, xs)]:
        if lst is None:
            func([])
        else:
            func(range(len(lst)), lst)
    if nums:
        for i, j in np.ndindex(m.shape):
            rgb = np.array(im.cmap(im.norm(m[i, j]))[:3])
            Y = np.dot(
                [0.2126, 0.7152, 0.0722],
                np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4),
            )
            a.text(
                j,
                i,
                str(m[i, j]),
                ha="center",
                va="center",
                color="#000000" if Y >= 0.179 else "white",
                size=5.8,
            )
    if cb:
        bar = fig.colorbar(im, ax=a, pad=0.035, aspect=24, fraction=0.048)
        bar.solids.set_rasterized(False)
        bar.outline.set_linewidth(0.35)
        bar.ax.tick_params(labelsize=5.5, length=1.6, pad=1)
        if unit:
            bar.set_label(unit, fontsize=5.9)
        bar.locator = ticker.MaxNLocator(nbins=5)
        bar.update_ticks()
    return im


def sampleheat(a):
    k = [0, 5, 9, 12, 17, 23]
    a.set_xticks(k, ids[k])
    a.axvline(11.5, c="white", lw=1)


def hist(a, values, edges, c=blue):
    a.hist(values, bins=edges, color=c, rwidth=0.92)
    a.set_xlim(edges[0], edges[-1])


def old(k, **kw):
    figstart(k, **kw)
    return data(k)


# F01–F03
s = old(1, split=100)
a = ax(0, "Workflow by input type", l=15, t=13, b=8)
heat(
    a,
    s["branches"],
    s["modes"],
    ["Convert", "QC", "Assem.", "Assess", "Detect", "Bin", "Link", "Annot.", "Comp.", "Quant."],
    cm=ListedColormap(["#E5E9EB", navy, green]),
)
a.tick_params(axis="x", labelsize=5.4)
key(a, ["Default", "Optional or input-dependent", "Skipped"], [navy, green, "#E5E9EB"])
for i, j in np.ndindex(s["branches"].shape):
    v = s["branches"][i, j]
    a.text(
        j,
        i,
        ["–", "●", "+"][v],
        va="center",
        ha="center",
        color="white" if v else black,
        fontsize=6,
    )
a = ax(1, "Input volume", ylabel="Sequence yield (Gb)", b=8)
boxes(a, s["volume_gb"].T, s["modes"][:4])
a = ax(2, "File formats", l=15, b=8)
heat(a, s["formats"], ["ONT", "HiFi", "Assembly"], ["POD5", "BAM", "FASTQ", "FASTA"], nums=True)
a = ax(3, "Read quality after conversion", "Mean read quality (Q)", "Reads", t=13)
for v, c in zip([s["ont_q"], s["hifi_q"]], pair):
    a.hist(v, bins=np.arange(5, 46), color=c, alpha=0.85)
key(a, ["Dorado (ONT)", "SAMtools (HiFi)"], pair)
end()
s = old(2)
a = ax(0, "Bases retained after filtering", ylabel="Bases retained (%)", b=8)
boxes(a, s["retained_pct"].T, ["fastp", "Filtlong", "HiFiAdapterFilt"])
a.set_ylim(84, 100.5)
a.set_yticks([85, 90, 95, 100])
a = ax(1, "Per-base sequence quality", "Read position (bp)", "Median quality (Q)", t=13)
for v, c in zip(s["quality"], [gray, blue]):
    a.plot(np.arange(1, 151), np.median(v, 0), color=c, lw=0.75)
    a.fill_between(np.arange(1, 151), *np.quantile(v, [0.25, 0.75], 0), color=c, alpha=0.23, lw=0)
key(a, ["Raw", "Filtered"], [gray, blue], ["-", "-"])
a.set_xlim(1, 150)
a = ax(2, "ONT read lengths", "Length (kb)", "Reads", l=14)
hist(a, np.minimum(s["ont_kb"], 29), np.arange(0, 31, 2), green)
a.set_xticks([0, 4, 8, 12, 16, 20, 24, 29], ["0", "4", "8", "12", "16", "20", "24", "≥28"])
a.axvline(np.median(s["ont_kb"]), ls="--", lw=0.65, c=black)
a.text(0.97, 0.91, "Median 5.3 kb", ha="right", transform=a.transAxes)
a = ax(3, "Read removal by sample", "Sample", "Reads removed (%)", t=13)
for j, c in enumerate(pair):
    a.scatter(
        x + (j - 0.5) * 0.31, s["host_removed_pct"][:, j], color=c, s=8, marker=["o", "^"][j], lw=0
    )
sample(a)
key(a, ["Short reads (Bowtie2)", "Long reads (minimap2)"], pair, ["o", "^"])
end()
s = old(3)
a = ax(0, "Assembly contiguity", "Median N50 (kb)", l=20)
bars(
    a,
    [*s["assembler"][:-1], "Supplied"],
    np.median(s["n50_kb"], 0),
    [blue, green, blue, blue, blue, green, gray],
    ".1f",
)
a = ax(1, "Assembly size and fragmentation", "Contigs (thousands)", "Assembly length (Mb)", t=13)
for j, c in enumerate([blue, green, blue, blue, blue, green, gray]):
    a.scatter(s["contig_thousands"][:, j], s["total_Mb"][:, j], s=6, c=c, alpha=0.8, lw=0)
key(a, ["Default", "Alternative", "Supplied"], [blue, green, gray], ["o"] * 3)
a = ax(2, "Contig coverage in X01", "Mean depth (×)", "Contigs")
v = s["coverage"]
hist(a, v, np.geomspace(v.min(), v.max(), 36))
a.set_xscale("log")
a.minorticks_off()
a.set_xticks([0.1, 1, 10, 100], ["0.1", "1", "10", "100"])
a = ax(3, "ONT assembly polishing", "Assembly length (Mb)", t=13)
v = s["total_Mb"][:8, 2]
w = s["polished_Mb"]
a.hlines(range(8), v, w, color=black, lw=0.55)
for vals, c, mark in zip([v, w], pair, ["o", "^"]):
    a.scatter(vals, range(8), c=c, marker=mark, s=11, lw=0, zorder=3)
a.set_yticks(range(8), ids[:8])
a.invert_yaxis()
key(a, ["Before", "After Medaka"], pair, ["o", "^"])
end()
s = old(4, split=98, height=130, ratio=0.43)
a = ax(0, "Support among selected contigs", "Contigs", l=15)
bars(a, s["tools"], s["co_support"].diagonal(), [blue, green, purple, red])
a = ax(1, "Pairwise support", l=16, b=7)
heat(a, s["co_support"], s["tools"], s["tools"], nums=True)
a = ax(2, "Exclusive tool combinations", l=15, b=5)
cs = s["support_patterns"]
counts = s["counts"]
a.bar(range(len(cs)), counts, width=0.64, color=navy)
a.set(ylim=(-305, 570), yticks=[0, 100, 200, 300, 400, 500], ylabel="Contigs")
a.set_xticks([])
a.spines["bottom"].set_position(("data", 0))
a.spines["left"].set_bounds(0, 500)
a.yaxis.set_label_coords(-0.119, 0.65)
for j, v in enumerate(counts):
    a.text(j, v + 11, str(v), ha="center", fontsize=5.8)
    yy = -np.arange(1, 5) * 65
    ix = np.flatnonzero(cs[j])
    a.plot([j, j], yy[ix[[0, -1]]], c=green, lw=0.7)
    a.scatter([j] * 4, yy, color=np.where(cs[j], green, pale), s=12, zorder=4, lw=0)
for nm, y in zip(s["tools"], yy):
    a.text(-0.02, y, nm, ha="right", va="center", transform=a.get_yaxis_transform(), fontsize=5.6)
a = ax(3, "Rules applied to the selected set", "Contigs meeting rule", l=22)
bars(
    a,
    ["Tiered", "Majority", "Intersection", "Weighted", "geNomad only"],
    s["rule_counts"],
    [green] + [blue] * 4,
)
end()
s = old(5, height=116)
a = ax(0, "Local candidates by evidence tier", "Sample", "Contigs", t=13)
stack(a, s["tier_counts"], ["Tier A", "Tier B", "Tier C"], tiers)
a = ax(1, "Circular candidates by tier", "Circular candidates (%)", l=13)
bars(
    a,
    ["Tier A", "Tier B", "Tier C"],
    [
        100 * np.mean([r["is_circular"] == "true" for r in calls if r["candidate_tier"] == v])
        for v in "ABC"
    ],
    tiers,
    ".1f",
)
a = ax(2, "Topology evidence", "Sample", "Candidates (%)", t=13)
stack(
    a,
    np.c_[s["circular"], tot - s["circular"]],
    ["Circular candidate", "Unknown"],
    [green, pale],
    True,
)
a = ax(3, "Candidate counts by length", "Length (kb)", l=14)
heat(
    a,
    s["by_tier"],
    ["Tier A", "Tier B", "Tier C"],
    ["<1", "1–3", "3–10", "10–30", "≥30"],
    nums=True,
)
end()
s = old(6)
a = ax(0, "MOB-recon assignment rate", "Sample", "Binned candidates (%)", t=13)
a.bar(x, 100 * s["mob_recon"] / tot, color=np.where(gx, blue, red), width=0.76)
a.set_ylim(0, 100)
sample(a)
key(a, ["X", "Y"], pair)
a.yaxis.set_major_locator(ticker.MaxNLocator(integer=True, nbins=5))
a = ax(1, "gplas2 graph structure", "Bins", "Nodes per bin")
bars(a, ["1", "2", "3–4", "5–8", "≥9"], np.histogram(s["gplas_nodes"], [1, 2, 3, 5, 9, np.inf])[0])
a = ax(2, "MOB-recon assignments", "Sample", "Contigs", t=13)
stack(a, np.c_[s["mob_recon"], tot - s["mob_recon"]], ["Binned", "Unassigned"], [green, pale])
a = ax(3, "Recycler paths", ylabel="Path length (kb)", b=8)
boxes(
    a,
    [s["recycler_kb"][:26], s["recycler_kb"][26:]],
    ["X (26 paths)", "Y (28 paths)"],
    pair,
    ["o", "^"],
)
end()
s = old(7)
a = ax(0, "PlasmidFinder replicon calls", "Hits")
bars(a, ["R01", "R02", "R03", "R04", "R05", "Other"], s["replicon_hits"], [blue] * 5 + [gray])
a = ax(1, "MOB-typer classes", "Sample", "Records (%)", t=13)
stack(a, s["mob_typer"], ["M1", "M2", "M3", "Unclassified"], [navy, green, gold, pale], True)
a = ax(2, "COPLA classification", ylabel="Classified candidates (%)", b=8)
two(a, s["copla_classified"] / tot * 100)
a = ax(3, "System calls by sample", "Sample", "Systems", t=13)
for j, k in enumerate(["conjscan", "macsyfinder"]):
    a.scatter(x + (j - 0.5) * 0.38, s[k], marker=["o", "s"][j], c=[blue, green][j], lw=0, s=8)
sample(a)
key(a, ["CONJScan", "MacSyFinder"], [blue, green], ["o", "s"])
a.set_ylim(-0.35, 9)
end()
s = old(8, split=104, refs=["cluster"])
a = ax(0, "MetaPhlAn community profiles", "Sample", "Relative abundance (%)", t=13)
stack(
    a,
    s["metaphlan"],
    ["T1", "T2", "T3", "T4", "T5", "Other"],
    [navy, green, red, purple, gold, pale],
    True,
)
a = ax(1, "Kraken2 read classification", ylabel="Classified reads (%)", b=8)
two(a, s["kraken2_percent"])
a = ax(2, "Binning and refinement", ylabel="Bins per sample", b=8)
boxes(
    a, s["mag_bins"].T, ["MetaBAT2", "CONCOCT", "SemiBin", "DAS Tool"], [blue, sky, purple, green]
)
a = ax(3, "CheckM2 quality and GTDB-Tk status", "Completeness (%)", "Contamination (%)", t=13)
for cond, c, mk in zip([True, False], [green, gray], ["o", "^"]):
    mask = s["gtdbtk_classified"] == cond
    a.scatter(
        s["checkm2_completeness"][mask],
        s["checkm2_contamination"][mask],
        color=c,
        marker=mk,
        s=5,
        edgecolors="white",
        linewidths=0.18,
        alpha=0.8,
    )
key(a, ["Classified", "Unclassified"], [green, gray], ["o", "^"])
a.set(xlim=(30, 100.8), ylim=(0, 17))
end()
s = old(9, height=118)
a = ax(0, "Classification records by resolution", l=23, b=8)
heat(
    a,
    s["classification_level_counts"],
    ["PlasmidHostFinder", "HOTSPOT"],
    ["Coarse", "Mid", "Fine", "Unassigned"],
    nums=True,
)
a = ax(1, "Co-abundance scores before filtering", "Correlation coefficient", "Records", t=13)
for v, c, ls in zip(s["co_abundance"], [blue, red], ["-", "--"]):
    a.stairs(*np.histogram(v, bins=np.linspace(-1, 1, 17)), color=c, ls=ls, lw=1)
key(a, ["Spearman", "Pearson"], pair, ["-", "--"])
a.set_xlim(-1, 1)
a = ax(2, "TETRA scores only", "Composition score", "Records")
hist(a, s["tetra_scores"], np.linspace(-1, 1, 28), purple)
a = ax(3, "Long-read bridge records", "Records", "Supporting reads", l=14)
bars(
    a,
    ["1", "2", "3–4", "5–9", "≥10"],
    np.histogram(s["bridge_support"], [1, 2, 3, 5, 10, np.inf])[0],
    green,
)
end()
s = old(10)
a = ax(0, "Coding sequences and protein calls", "Bakta coding sequences", "Prodigal proteins", t=13)
lims = [90, 350]
a.plot(lims, lims, ls="--", color=gray, lw=0.65)
groups(a, s["bakta"], s["prodigal"])
a.set(xlim=lims, ylim=lims)
a = ax(1, "Annotation records by tool", ylabel="Records per sample", b=8)
boxes(a, s["hits"].T, ["AMRFinderPlus", "ABRicate", "RGI"], [blue, green, purple])
a = ax(2, "Structural annotations", "Sample", l=18, r=7)
heat(a, s["structure"].T, ["ISEScan", "IntegronFinder"], None, lo=0, cb=True, unit="Records")
sampleheat(a)
a = ax(3, "Annotation output status", "Samples", l=23, t=13)
ex = s["annotation_status"]
cs = [navy, sky, pale]
for j, c in enumerate(cs):
    left = ex[:, :j].sum(1)
    a.barh([0, 1], ex[:, j], left=left, color=c, height=0.56)
    for i in [0, 1]:
        a.text(
            left[i] + ex[i, j] / 2,
            i,
            str(ex[i, j]),
            ha="center",
            va="center",
            color=black if j else "white",
            size=5.6,
        )
a.set_yticks([0, 1], ["eggNOG-mapper", "MOB-suite"])
a.set_xlim(0, 24)
a.set_xticks(range(0, 25, 4))
a.set_ylim(1.55, -0.55)
key(a, ["Records", "Empty", "Not run"], cs)
end()
s = old(11, height=117)
a = ax(0, "MMseqs2 cluster sizes", "Clusters", "Contigs per cluster", l=15)
bars(
    a,
    ["1–5", "6–10", "11–15", "16–30", ">30"],
    np.histogram(s["cluster_sizes"], [1, 6, 11, 16, 31, np.inf])[0],
)
a = ax(1, "BLASTn reference matches", "Sample", "Contigs", t=13)
stack(a, np.c_[s["blast_hits"], tot - s["blast_hits"]], ["Hit", "No hit"], [green, pale])
a = ax(2, "MUMmer reference coverage", ylabel="Reference coverage (%)", b=8)
boxes(a, s["mummer_pct"].T, ["Ref. " + str(i + 1) for i in range(6)], [blue] * 6)
a.set_ylim(0, 101)
a = ax(3, "clinker output status", "Samples", l=20)
bars(
    a,
    ["Plot created", "Insufficient input", "Not enabled"],
    s["clinker_status"],
    [green, sky, gray],
)
end()
s = old(12)
a = ax(0, "Local depth in hybrid samples", "Short reads (×)", "Long reads (×)", t=13)
groups(a, s["short_depth"], s["long_depth"])
a = ax(1, "Candidate share of all alignments", "Sample", "Alignments (%)", t=13)
a.bar(x, s["candidate_pct"], color=np.where(gx, blue, red), width=0.76)
sample(a)
key(a, ["X", "Y"], pair)
a = ax(2, "Highest mean coverage", "Sample", l=11, r=7)
choose = np.argsort(-A.mean(0))[:10]
heat(a, np.log2(1 + A.T[choose]), feat[choose], None, lo=0, cb=True, unit="log2(1 + depth)")
sampleheat(a)
a = ax(3, "Normalized abundance", "Mean RPKM", "Mean TPM", l=15)
a.scatter(s["rpkm"].mean(0), s["tpm"].mean(0), color=green, lw=0, s=6, alpha=0.75)
a.set(xscale="log", yscale="log")
a.minorticks_off()
for axis in [a.xaxis, a.yaxis]:
    axis.set_major_formatter(ticker.StrMethodFormatter("{x:g}"))
end()
figstart(13, height=111)
for j, (k, title, y) in enumerate(
    [
        ("richness", "Observed richness", "Detected features"),
        ("shannon", "Shannon diversity", "Shannon index"),
        ("simpson", "Gini–Simpson diversity", "1 − sum of squared proportions"),
        ("pielou", "Pielou evenness", "Evenness"),
    ]
):
    a = ax(j, title, ylabel=y, l=15, b=8)
    v = col([r for r in alpha if r["metric"] == k], "value")
    two(a, v)
    a.set_xticks(
        [0, 1],
        [f"{g}   (median {np.median(v[group_ids == g]):.{1 if not j else 3}f})" for g in "XY"],
    )
end()
s = old(14, split=84, ratio=0.58, height=140, refs=["disp"])
a = ax(0, "Bray–Curtis dissimilarity", l=9, r=9, b=8)
bd = D.copy()
np.fill_diagonal(bd, np.nan)
heat(a, bd, lo=0.30, hi=0.62, cb=True, square=True)
sampleheat(a)
k = [0, 5, 9, 12, 17, 23]
a.set_yticks(k, ids[k])
a.axhline(11.5, color="white", lw=1)
a = ax(
    1,
    "Principal coordinates",
    f"PCoA 1 ({s['positive_pct'][0]:.1f}%)",
    f"PCoA 2 ({s['positive_pct'][1]:.1f}%)",
    l=14,
    t=13,
)
for f in [a.axhline, a.axvline]:
    f(0, color=gray, lw=0.45, ls="--")
groups(a, *s["pcoa"].T)
for mask, c in zip([gx, ~gx], pair):
    vals = s["pcoa"][mask]
    centre = vals.mean(0)
    for p in vals:
        a.plot(*np.array([centre, p]).T, color=c, alpha=0.45, lw=0.52, zorder=1)
    a.scatter(*centre, c="white", edgecolors=c, marker="D", s=16, zorder=5, lw=0.9)
entry["panels"][-1]["desc"] = (
    "圆点和三角形分别表示 X 与 Y，空心菱形为各组在前两轴上的均值，连线仅表示样本相对位置。"
)
a = ax(2, "Pairwise dissimilarity", ylabel="Bray–Curtis distance", b=8)
k = np.triu_indices(12, 1)
boxes(
    a,
    [D[:12, :12][k], D[12:, 12:][k], D[:12, 12:].ravel()],
    ["X–X (66)", "Y–Y (66)", "X–Y (144)"],
    pair + [green],
    ["o", "^", "s"],
    4.8,
)
a = ax(3, "Positive eigenvalues", "Principal coordinate", "Explained variation (%)")
a.bar(np.arange(1, 11), s["positive_pct"][:10], color=[navy, navy] + [sky] * 8, width=0.7)
a.set_xticks(range(1, 11))
a.text(
    0.98,
    0.91,
    f"First two axes: {s['positive_pct'][:2].sum():.1f}%",
    transform=a.transAxes,
    ha="right",
)
end()
s = old(15, height=130)
for j, (v, z, title, names) in enumerate(
    [(fc, q, "Welch test (coverage)", feat), (dfc, dq, "DESeq2 (integer counts)", feat[wi])]
):
    a = ax(j, title, "log2 fold change (X / Y)", "−log10(BH-adjusted P)", t=13)
    sig = z < 0.05
    score = -np.log10(z)
    a.axhline(-np.log10(0.05), ls="--", color=black, lw=0.5)
    a.axvline(0, c=gray, ls=":", lw=0.55)
    for mask, c, mk in zip(
        [~sig, sig & (v > 0), sig & (v < 0)], [gray, blue, red], ["o", "o", "^"]
    ):
        a.scatter(v[mask], score[mask], c=c, marker=mk, lw=0.22, s=9, edgecolors="white")
    key(a, ["Higher in X", "Higher in Y", "Not significant"], [blue, red, gray], ["o", "^", "o"])
    for test in [v < 0, v > 0]:
        pos = np.argmax(score * test)
        a.annotate(
            names[pos],
            (v[pos], score[pos]),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            size=5.6,
        )
    a.set(xlim=(-3.25, 3.25), ylim=(-max(score) * 0.03, max(score) * 1.2))
a = ax(
    2, "Effect direction in shared tests", "Welch log2 fold change", "DESeq2 log2 fold change", t=13
)
a.plot([-3, 3], [-3, 3], ls="--", lw=0.6, c=gray)
a.scatter(
    fc[wi],
    dfc,
    c=np.where((q[wi] < 0.05) & (dq < 0.05), green, gray),
    s=9,
    edgecolors="white",
    lw=0.24,
)
key(a, ["Both significant", "Other"], [green, gray], ["o", "o"])
a.set(xlim=(-3, 3), ylim=(-3, 3))
a = ax(3, "Agreement at adjusted P < 0.05", l=24, b=9)
heat(a, s["overlap"], ["Welch <0.05", "Welch ≥0.05"], ["DESeq2 <0.05", "DESeq2 ≥0.05"], nums=True)
end()
s = old(16, height=144, ratio=0.59)


def network(name):
    m = tsv("data/12_network/" + name + ".tsv")
    return np.array([[float(r[f]) for f in feat] for r in m])


R = network("correlation")
C = network("covariance")
order = [list(feat).index(f) for f in s["feature_order"]]
for j, (mat, n, lim) in enumerate([(R, "FastSpar correlation", 1), (C, "FastSpar covariance", 7)]):
    a = ax(j, n, l=8, r=9, b=7)
    z = mat[order][:, order].copy()
    np.fill_diagonal(z, np.nan)
    heat(a, z, cm=divc, lo=-lim, hi=lim, cb=True, square=True)
    marks = [0, 29, 59, 89, 119]
    for f in [a.set_xticks, a.set_yticks]:
        f(marks, [str(i + 1) for i in marks])
a = ax(2, "All feature pairs", "Correlation", "Pairs")
v = R[np.triu_indices(120, 1)]
edges = np.linspace(-1, 1, 41)
a.bar(
    edges[:-1] + 0.025,
    np.histogram(v, edges)[0],
    width=0.046,
    color=np.where(edges[:-1] < 0, red, blue),
)
a.set_xlim(-1, 1)
a.text(0.99, 0.9, "7,140 pairs", transform=a.transAxes, ha="right")
a = ax(3, "Subset of 12 features (|r| ≥ 0.50)", l=8, r=6, t=12, b=3)
a.set_axis_off()
key(a, ["Positive", "Negative"], pair, ["-", "--"], at=(0, 1.015))
theta = np.linspace(0.5 * np.pi, 2.5 * np.pi, 12, endpoint=False)
xy = np.c_[np.cos(theta), np.sin(theta)]
for i, j in zip(*np.triu_indices(12, 1)):
    c = R[i, j]
    if abs(c) >= 0.5:
        a.plot(
            *xy[[i, j]].T,
            color=blue if c > 0 else red,
            ls="-" if c > 0 else "--",
            lw=0.52 + (abs(c) - 0.5) * 1.7,
            alpha=0.78,
        )
a.scatter(*xy.T, color=black, s=12, edgecolors="white", lw=0.35, zorder=4)
for i, (u, v) in enumerate(xy):
    a.text(1.24 * u, 1.25 * v, feat[i], ha="center", va="center", fontsize=5.8)
a.set(xlim=(-1.6, 1.6), ylim=(-1.42, 1.42))
end()
s = old(17, height=110)
a = ax(0, "Stages in the original report", "Workflow stage", l=3, t=16, b=15)
observed = np.array([r["present"] for r in read("data/report/report_data.json")["sections"]])
heat(a, observed[None, :], xs=[f"{i:02}" for i in range(13)], cm=ListedColormap(["#E6EBEE", navy]))
for i, v in enumerate(observed):
    a.text(i, 0, "+" if v else "–", ha="center", va="center", color="white" if v else black)
key(a, ["Recorded", "No record"], [navy, "#E6EBEE"])
a = ax(1, "Sample counts", "Samples", l=22)
din = read("data/11_diversity/candidate_plasmid_contigs/diversity_status.json")
bars(
    a,
    ["Input", "Validated", "Diversity", "DESeq2 fit", "FastSpar"],
    [
        len(ids),
        read("data/tables/validation.json")["tables"]["plasmids"]["samples"],
        len(din["sample_ids"]),
        sum(r["used_in_fit"] == "TRUE" for r in tsv("data/11_diversity/deseq2_status.tsv")),
        len(read("data/12_network/network_status.json")["included_sample_ids"]),
    ],
    [blue] * 3 + [green] * 2,
)
tn = ["QC", "Assembly", "Evaluation", "Detection", "Annotation", "Mapping", "Statistics"]
a = ax(2, "Illustrative task timeline", "Time since start (min)", l=17)
a.barh(
    range(7),
    s["duration"],
    left=s["minutes"],
    color=[blue, blue, sky, green, sky, green, navy],
    height=0.56,
)
a.set_yticks(range(7), tn)
a.invert_yaxis()
a = ax(3, "Illustrative peak memory", "Peak memory (GB)", l=17)
bars(a, tn, s["memory_gb"], [blue, blue, sky, green, sky, green, navy])
end()


# Six new figure families, all numerical summaries on the same fixed cohort.
def panel(i, title, cn, desc, *args, **kw):
    return ax(i, title, *args, cn=cn, desc=desc, **kw)


def curve(a, xv, y, c, ls="-", marker=None):
    a.plot(xv, y, color=c, ls=ls, marker=marker, ms=2.5, lw=1, clip_on=False)


def simplelog(a, direction="y"):
    getattr(a, "set_" + direction + "scale")("log")
    getattr(a, direction + "axis").set_major_formatter(ticker.FuncFormatter(lambda v, p: f"{v:g}"))
    a.minorticks_off()


figstart(
    18,
    "样本累积与特征发现",
    "把同一队列的样本顺序随机打乱 2,000 次，比较共享覆盖与本地入选记录随样本数增加而累积的速度。",
    "每次均无放回抽样，带状区域为随机顺序的第 2.5 和 97.5 百分位。曲线止于观测队列，不能据此估计未观察到的特征总数。",
    ["rare", "virgo"],
)
perms = np.array([rng.permutation(24) for _ in range(2000)])
acc = [np.logical_or.accumulate(mm[perms], axis=1).sum(2) for mm in [detected, L]]
assert all((v[:, -1] == 120).all() for v in acc)
a = panel(
    0,
    "Feature accumulation",
    "特征累积",
    "两条曲线取随机样本顺序下的平均累计特征数，条带表示顺序引起的波动。",
    "Samples included",
    "Distinct features",
    t=13,
)
out = []
for v, c, ls, lab in zip(acc, [blue, green], ["-", "--"], ["shared", "local"]):
    lo, hi = np.quantile(v, [0.025, 0.975], axis=0)
    means = v.mean(0)
    a.fill_between(x + 1, lo, hi, color=c, alpha=0.16, lw=0)
    curve(a, x + 1, means, c, ls)
    out.extend(
        [
            [lab, j + 1, means[j], lo[j], hi[j], (means[j] - means[j - 1] if j else means[j])]
            for j in x
        ]
    )
a.set(xlim=(1, 24), ylim=(0, 126), xticks=[1, 4, 8, 12, 16, 20, 24])
key(a, ["Shared detection", "Local selection"], [blue, green], ["-", "--"])
save("F18_accumulation", "scope n_samples mean p025 p975 mean_gain", out)
a = panel(
    1,
    "Additional discoveries",
    "增量发现",
    "从第 2 个样本开始，逐步计算每多纳入一个样本平均新增的特征数。",
    "Sample added",
    "Mean new features",
    t=13,
)
for v, c, ls, mark in zip(acc, [blue, green], ["-", "--"], ["o", "^"]):
    curve(a, x[1:] + 1, np.diff(v.mean(0)), c, ls, mark)
a.set(xticks=[2, 4, 8, 12, 16, 20, 24], xlim=(1.7, 24.3), ylim=(-0.55, None))
key(a, ["Shared detection", "Local selection"], [blue, green], ["o", "^"])
a = panel(
    2,
    "Detection frequency",
    "检出样本数",
    "每根柱表示恰好在该数量样本中出现的共享特征数。",
    "Samples with detection",
    "Features",
    t=13,
)
for j, (mat, c) in enumerate(zip([detected, L], [blue, green])):
    a.bar(x + 1 + (j - 0.5) * 0.42, np.bincount(mat.sum(0), minlength=25)[1:], width=0.4, color=c)
key(a, ["Shared detection", "Local selection"], [blue, green])
a.set(xlim=(0.25, 24.75), xticks=[1, 4, 8, 12, 16, 20, 24])
a = panel(
    3,
    "Sensitivity to prevalence cut-off",
    "检出率阈值敏感性",
    "沿横轴提高最低检出率要求，绘出仍然保留的特征数。阈值仅作描述。",
    "Minimum prevalence (%)",
    "Retained features",
    t=13,
)
thresholds = np.arange(101)
lines = []
for mat, c, ls in zip([detected, L], [blue, green], ["-", "--"]):
    lines.append((mat.sum(0)[None, :] * 100 >= thresholds[:, None] * 24).sum(1))
    a.step(thresholds, lines[-1], where="pre", color=c, ls=ls)
a.set(xlim=(0, 100), ylim=(-2, 126))
key(a, ["Shared detection", "Local selection"], [blue, green], ["-", "--"])
save("F18_retention", "minimum_pct shared local", zip(thresholds, *lines))
end()
figstart(
    19,
    "检出率与相对丰度",
    "同一特征在多少份样本中可见，与它在样本中占多大比例，是两个不同的问题。使用共享候选子集内的覆盖度比例。",
    "检出定义为覆盖度大于零。均值包含零值。按各组平均相对覆盖度分别排序，两个组的同一名次可能对应不同特征。",
    ["prevalence", "rare"],
)
px, py = [P[m].mean(0) * 100 for m in [gx, ~gx]]
ox, oy = [detected[m].mean(0) * 100 for m in [gx, ~gx]]
a = panel(
    0,
    "Prevalence and abundance",
    "检出率与丰度",
    "每个点为一个共享特征，纵轴为平均覆盖度比例，采用对数坐标。",
    "Prevalence (%)",
    "Mean relative coverage (%)",
    l=15,
)
a.scatter(
    detected.mean(0) * 100,
    P.mean(0) * 100,
    s=10,
    lw=0.25,
    color=green,
    alpha=0.75,
    edgecolors="white",
)
simplelog(a)
a.set_xlim(25, 103)
a = panel(
    1,
    "Prevalence by group",
    "两组检出率",
    "点面积与相同检出率组合下的特征数成正比。虚线为两组相同。",
    "Prevalence in X (%)",
    "Prevalence in Y (%)",
    t=13,
)
uv, num_pairs = np.unique(np.c_[ox, oy], axis=0, return_counts=True)
a.plot([0, 100], [0, 100], color=gray, ls="--", lw=0.6)
a.scatter(*uv.T, s=10 * num_pairs, c=blue, alpha=0.78, lw=0.3, edgecolor=navy)
a.set(xlim=(-5, 110), ylim=(-5, 110), xticks=range(0, 101, 25), yticks=range(0, 101, 25))
a.legend(
    handles=[
        Line2D(
            [],
            [],
            marker="o",
            lw=0,
            ms=np.sqrt(10 * i),
            label=f"{i} features" if i > 1 else "1 feature",
            mec=navy,
            mew=0.3,
            color=blue,
        )
        for i in [1, 5, 15]
    ],
    loc="lower left",
    bbox_to_anchor=(0, 1.02),
    ncol=3,
    borderaxespad=0,
    handlelength=1.5,
    columnspacing=1.2,
)
a = panel(
    2,
    "Rank–abundance profiles",
    "丰度排序",
    "两组分别按组内平均覆盖度比例降序排列，纵轴为对数坐标。",
    "Rank within group",
    "Mean relative coverage (%)",
    l=15,
    t=13,
)
b = panel(
    3,
    "Cumulative dominance",
    "累积优势度",
    "每组前 k 个特征对组内平均覆盖度比例的累积贡献。灰线标出 50%。",
    "Number of top-ranked features",
    "Cumulative share (%)",
    t=13,
)
ranks = np.arange(1, 121)
sorted_data = []
for v, c, ls in zip([px, py], pair, ["-", "--"]):
    z = np.sort(v)[::-1]
    sorted_data.append(z)
    curve(a, ranks, z, c, ls)
    curve(b, ranks, np.cumsum(z), c, ls)
simplelog(a)
b.axhline(50, ls=":", lw=0.65, c=black)
b.set_ylim(0, 102)
for axis in [a, b]:
    axis.set_xlim(1, 120)
    axis.set_xticks([1, 20, 40, 60, 80, 100, 120])
    key(axis, ["X", "Y"], pair, ["-", "--"])
save(
    "F19_features",
    "feature prevalence_X_pct prevalence_Y_pct mean_relative_X_pct mean_relative_Y_pct",
    zip(feat, ox, oy, px, py),
)
save(
    "F19_ranks",
    "rank X_pct Y_pct cumulative_X_pct cumulative_Y_pct",
    zip(ranks, *sorted_data, *np.cumsum(sorted_data, axis=1)),
)
end()
figstart(
    20,
    "效应量、置信区间与单样本影响",
    "按模拟设计固定展示 F001–F020，包含 16 个设定了覆盖度偏移的特征和 4 个未设偏移的参照。每行对应同一特征。",
    "区间为组内分层重抽样 5,000 次的百分位区间，不作多重校正。删一范围只反映当前样本的影响，不是置信区间。独立两组各 12 例。",
    ["forest", "cmd"],
    height=128,
)


def gstat(u, v):
    n = u.shape[-2]
    m = v.shape[-2]
    sd = np.sqrt(((n - 1) * u.var(-2, ddof=1) + (m - 1) * v.var(-2, ddof=1)) / (n + m - 2))
    return np.divide(
        (u.mean(-2) - v.mean(-2)) * (1 - 3 / (4 * (n + m) - 9)),
        sd,
        out=np.full_like(sd, np.nan),
        where=sd > 0,
    )


sel = np.arange(20)
g = gstat(A[gx], A[~gx])
assert np.max(abs(g - col(wt, "effect_size"))) < 5.01e-7
boots = gstat(
    A[gx][:, sel][rng.integers(0, 12, (5000, 12))], A[~gx][:, sel][rng.integers(0, 12, (5000, 12))]
)
lo, hi = np.nanquantile(boots, [0.025, 0.975], axis=0)
loo = np.array([gstat(A[gx & (x != i)], A[(~gx) & (x != i)]) for i in x])
gmin, gmax = loo.min(0), loo.max(0)
yc = np.where(g[sel] > 0, blue, red)
for j, (u, w, title, cn, dscr, xlab) in enumerate(
    [
        (
            0,
            68,
            "Standardized difference",
            "标准化效应",
            "点为 Hedges g，横线为逐特征 95% bootstrap 区间。正值为 X 较高。",
            "Hedges g (X − Y), 95% CI",
        ),
        (
            68,
            34,
            "Mean depth",
            "组均值",
            "在同一行对照两组的平均覆盖度。圆点代表 X，三角代表 Y。",
            "Depth (×)",
        ),
        (
            102,
            46,
            "Leave-one-out range",
            "删一敏感性",
            "横线连接逐个剔除 24 个样本后效应量的最小值和最大值。点为全样本估计。",
            "Hedges g (X − Y)",
        ),
        (
            148,
            35,
            "Welch test",
            "校正后显著性",
            "沿用全部 120 个特征的 BH 校正结果。竖虚线对应校正后 P = 0.05。",
            "−log10(adjusted P)",
        ),
    ]
):
    a = panel(
        j, title, cn, dscr, xlab, region=(u, 0, w, 123), l=12 if j == 0 else 3, r=3, t=14, b=11
    )
    a.set_ylim(19.7, -0.7)
    a.set_yticks(sel, feat[sel] if j == 0 else [""] * len(sel))
    a.tick_params(axis="y", length=0)
    a.spines["left"].set_visible(False)
    for y in range(0, 20, 2):
        a.axhspan(y - 0.5, y + 0.5, fc="#F1F4F5", lw=0, zorder=-4)
    a.axhline(15.5, c=gray, lw=0.48, ls="--")
    if j in [0, 2]:
        a.axvline(0, color=black, lw=0.55, ls=":")
        a.hlines(sel, lo if not j else gmin[sel], hi if not j else gmax[sel], color=black, lw=0.55)
        a.scatter(g[sel], sel, s=10, color=yc, lw=0, zorder=3)
        if j == 0:
            key(a, ["X higher", "Y higher"], pair, ["o", "o"])
        else:
            a.xaxis.set_major_locator(ticker.MaxNLocator(nbins=4))
    if j == 1:
        for mask, c, mk in zip([gx, ~gx], pair, ["o", "^"]):
            a.scatter(A[mask].mean(0)[sel], sel, s=9, c=c, marker=mk, lw=0.1)
        groupkey(a)
        simplelog(a, "x")
    if j == 3:
        a.axvline(-np.log10(0.05), ls="--", lw=0.6, c=black)
        a.barh(sel, -np.log10(q[sel]), height=0.49, color=np.where(q[sel] < 0.05, navy, gray))
        a.set_xticks([0, 1, 2, 3])
        a.set_xlim(0, 3.2)
save(
    "F20_effects",
    "feature g ci_low ci_high valid_resamples mean_X mean_Y loo_min loo_max Welch_BH",
    zip(
        feat[sel],
        g[sel],
        lo,
        hi,
        np.isfinite(boots).sum(0),
        A[gx].mean(0)[sel],
        A[~gx].mean(0)[sel],
        gmin[sel],
        gmax[sel],
        q[sel],
    ),
)
save(
    "F20_leave_one_out",
    "excluded_sample " + " ".join(feat),
    ([sid, *v] for sid, v in zip(ids, loo)),
)
end()
figstart(
    21,
    "组间组成与组内离散度检验",
    "比较基于覆盖度比例的 Bray–Curtis 距离和基于检出状态的 Jaccard 距离。两种距离各做一次 PERMANOVA 和一次 PERMDISP。",
    "独立样本按标签置换 4,999 次，四项检验统一做 BH 校正。Bray–Curtis 的两项检验均过线，不能把分群仅归因于中心差异。",
    ["disp"],
    height=133,
)
tests = tsv("source/F21_tests.tsv")
dist = tsv("source/F21_dispersion.tsv")
assert list(ids) == [r["sample_id"] for r in dist]
for j, (k, nm) in enumerate(zip(["Bray", "Jaccard"], ["Bray–Curtis", "Jaccard"])):
    test = tests[2 * j]
    v = col(tsv(f"source/F21_null_{k}.tsv"), "pseudo_F")
    actual = float(test["F"])
    assert abs(float(test["p"]) - (1 + sum(v >= actual - 1e-10)) / 5000) < 1e-8
    a = panel(
        j,
        nm + " | PERMANOVA",
        nm + " 置换检验",
        "柱为随机置换的伪 F 分布，黑色虚线为实际分组统计量。",
        "Pseudo-F",
        "Permutations",
        l=14,
        t=14,
    )
    edges = np.linspace(0, max(v.max(), actual) * 1.10, 48)
    hist(a, v, edges, sky if not j else "#7DC7AE")
    a.axvline(actual, color=black, ls="--", lw=0.8)
    a.text(
        0,
        1.065,
        f"F = {actual:.2f}     R² = {float(test['R2']):.3f}     P = {float(test['p']):.3g}     q = {float(test['q']):.3g}",
        size=6,
        transform=a.transAxes,
    )
for j, (k, nm) in enumerate(zip(["Bray", "Jaccard"], ["Bray–Curtis", "Jaccard"])):
    test = tests[2 * j + 1]
    v = col(dist, k)
    a = panel(
        j + 2,
        nm + " | PERMDISP",
        nm + " 离散度",
        "点表示各样本到组内空间中位数的偏差校正距离。坐标范围因距离而异。",
        ylabel="Distance to spatial median",
        t=14,
        b=8,
        l=14,
    )
    two(a, v)
    a.text(
        0,
        1.065,
        f"F = {float(test['F']):.2f}     P = {float(test['p']):.3g}     q = {float(test['q']):.3g}",
        size=6,
        transform=a.transAxes,
    )
end()
figstart(
    22,
    "共享特征的聚类热图与伴随指标",
    "按 log2(1 + 覆盖度) 在样本间的方差筛选前 30 个特征，再逐行标准化。对样本和特征分别按欧氏距离与平均连接法聚类。",
    "所有列和行均由数值决定顺序，聚类没有使用组别。右侧指标与热图各行一一对应。聚类和选取高变特征仅作探索性展示。",
    ["cluster", "prevalence"],
    height=153,
)
logA = np.log2(1 + A)
pick = np.argsort(-logA.var(0, ddof=1))[:30]
Z = logA[:, pick].T
Z = (Z - Z.mean(1)[:, None]) / Z.std(1, ddof=1)[:, None]
Zr = linkage(Z, "average", optimal_ordering=True)
Zs = linkage(Z.T, "average", optimal_ordering=True)
oi = leaves_list(Zr)
oj = leaves_list(Zs)
sel = pick[oi]
a = panel(
    0,
    "Variable features",
    "双向聚类",
    "蓝色为高于行均值，橙色为低于行均值。样本上方色条给出组别。颜色在 ±2.5 个标准差处截断。",
    region=(0, 0, 95, 148),
    l=14,
    r=3,
    t=26,
    b=13,
)
heat(a, np.clip(Z[oi][:, oj], -2.5, 2.5), feat[sel], ids[oj], -2.5, 2.5, divc)
a.tick_params(axis="x", labelrotation=90, labelsize=5.5)
for tree, z in [(Zs, axes(14, 9, 78, 12)), (Zr, axes(1, 26, 5, 109))]:
    res = dendrogram(tree, no_plot=True)
    for xx, yy in zip(res["icoord"], res["dcoord"]):
        if tree is Zs:
            z.plot(xx, yy, c=black, lw=0.46)
        else:
            z.plot(yy, xx, c=black, lw=0.42)
    if tree is Zs:
        z.set_xlim(0, 240)
        z.set_ylim(bottom=0)
    else:
        z.set_ylim(300, 0)
        z.set_xlim(left=tree[:, 2].max() * 1.03, right=0)
    z.axis("off")
kax = axes(14, 22, 78, 3)
heat(kax, gx[oj][None, :].astype(int), cm=ListedColormap([red, blue]))
key(a, ["X", "Y"], pair, at=(0.63, 1.165))
cb = fig.colorbar(
    a.collections[0], cax=axes(98, 14, 27, 2.4), orientation="horizontal", ticks=[-2.5, 0, 2.5]
)
cb.solids.set_rasterized(False)
cb.ax.tick_params(labelsize=5.2, length=1, pad=1)
cb.outline.set_visible(False)
txt(98, 10.8, "Row z-score", 5.8)
for j, (u, w, label, title, cap, vals, xlab) in enumerate(
    [
        (
            95,
            30,
            "Prevalence",
            "总体检出率",
            "各特征在 24 个样本中的检出比例。",
            detected[:, sel].mean(0) * 100,
            "Samples (%)",
        ),
        (
            125,
            27,
            "Mean",
            "平均覆盖度",
            "样本间的平均覆盖度，包含零值。",
            A[:, sel].mean(0),
            "Depth (×)",
        ),
        (
            152,
            31,
            "Contrast",
            "覆盖度变化",
            "X 对 Y 的平均覆盖度比取以 2 为底的对数。",
            fc[sel],
            "log2 fold change",
        ),
    ]
):
    b = panel(j + 1, label, title, cap, xlab, region=(u, 0, w, 148), l=2, r=3, t=26, b=13)
    b.set_ylim(29.5, -0.5)
    b.set_yticks([])
    b.spines["left"].set_visible(False)
    b.barh(np.arange(30), vals, height=0.69, color=[green, navy, np.where(vals > 0, blue, red)][j])
    if j == 0:
        b.set(xticks=[0, 50, 100], xlim=(0, 100))
    if j == 1:
        b.xaxis.set_major_locator(ticker.MaxNLocator(nbins=3, integer=True))
    if j == 2:
        b.axvline(0, c=black, lw=0.45)
        b.set(xticks=[-2, 0, 2], xlim=(-3, 3))
        key(b, ["X > Y", "Y > X"], pair, at=(-0.02, 1.05), ncol=1)
save(
    "F22_heatmap",
    "feature prevalence_pct mean_depth log2fc " + " ".join(ids[oj]),
    (
        [feat[f], detected[:, f].mean() * 100, A[:, f].mean(), fc[f], *Z[i, oj]]
        for f, i in zip(sel, oi)
    ),
)
end()
figstart(
    23,
    "本地入选与共享检出的差别",
    "将样本内候选映射到模拟共享编号，按同一编号比较本地是否入选与共享覆盖度是否大于零。两种统计口径回答不同问题。",
    "模拟器把本地候选设为共享检出集合的子集。图中的单向差距由此设定产生，不能解读成漏检率或真实性能优势。",
    ["mapping"],
    height=127,
)
nl = L.sum(1)
nd = detected.sum(1)
a = panel(
    0,
    "Matched sample counts",
    "逐样本配对",
    "同一根线连接一个样本的两个计数，沿横轴按组排列。",
    "Sample",
    "Features",
    t=13,
)
a.vlines(x, nl, nd, color=gray, lw=0.65)
for v, c, mk in zip([nl, nd], [green, blue], ["o", "s"]):
    a.scatter(x, v, color=c, marker=mk, s=9, lw=0, zorder=3)
sample(a)
key(a, ["Local selection", "Shared detection"], [green, blue], ["o", "s"])
a = panel(
    1,
    "Difference within sample",
    "配对差值",
    "按组显示每个样本的共享检出数减去本地入选数。",
    ylabel="Shared minus local (features)",
    b=8,
)
two(a, nd - nl)
a = panel(
    2,
    "Prevalence by definition",
    "两种检出率定义",
    "点面积代表取相同数值的特征数，虚线为两者相等。",
    "Local selection (%)",
    "Shared detection (%)",
    t=13,
)
freq, nn = np.unique(np.c_[L.mean(0), detected.mean(0)] * 100, axis=0, return_counts=True)
a.plot([0, 100], [0, 100], ls="--", lw=0.55, c=black)
a.scatter(*freq.T, s=10 * nn, c=green, lw=0.25, edgecolors=black, alpha=0.75)
a.set(xlim=(-3, 103), ylim=(-3, 108), xticks=range(0, 101, 25), yticks=range(0, 101, 25))
a.legend(
    handles=[
        Line2D(
            [],
            [],
            marker="o",
            lw=0,
            ms=np.sqrt(10 * i),
            label=f"{i} features" if i > 1 else "1 feature",
            mec=black,
            mew=0.25,
            color=green,
        )
        for i in [1, 3, 5]
    ],
    loc="lower left",
    bbox_to_anchor=(0, 1.02),
    ncol=3,
    borderaxespad=0,
)
a = panel(
    3,
    "All sample–feature observations",
    "测量状态交叉表",
    "每格为对应状态组合的样本与特征对数，四格合计 2,880。",
    l=22,
    b=9,
)
cross = np.array(
    [[((L == i) & (detected == j)).sum() for j in [True, False]] for i in [True, False]]
)
heat(a, cross, ["Selected", "Not selected"], ["Depth > 0", "Depth = 0"], nums=True)
save("F23_match", "sample group local shared difference", zip(ids, group_ids, nl, nd, nd - nl))
save("F23_prevalence", "feature local_samples shared_samples", zip(feat, L.sum(0), detected.sum(0)))
end()
assert len(book) == 23
for n in [0, 1]:
    book[15]["panels"][n]["desc"] = (
        "蓝色为正，橙色为负。横纵轴均为 120 个共享特征，刻度为重排后的位置。"
    )
book[16]["panels"][0]["desc"] = (
    "根据 report_data.json 绘制，深蓝色加号表示有记录，灰色短线表示未记录。"
)
book[18]["panels"][1]["desc"] = "点面积与相同检出率组合下的特征数成正比。虚线为两组相同。"
book[13]["note"] = (
    "同一样本会参与多对距离，样本对并非独立重复。PCoA 各轴占比以正特征值总和为分母。组间差异和组内离散度检验见 F21。"
)
book[15]["note"] = (
    "边仅表示相关，无法据此推断因果。面板 d 的阈值控制显示密度，未作显著性或稳定性检验。协方差矩阵有一对镜像值相差 0.0001，保留原值。"
)
book[10]["note"] = book[10]["note"].replace("面板 D", "面板 d")
book[11]["note"] = book[11]["note"].replace("A 为", "a 为").replace("B–D", "b–d")
for row in book[17:]:
    for panel_info in row["panels"]:
        panel_info["tools"] = {
            18: "accumulation prevalence",
            19: "rank abundance dominance",
            20: "Hedges g bootstrap leave-one-out Welch",
            21: "vegan adonis2 betadisper PERMANOVA PERMDISP",
            22: "hierarchical clustering heatmap",
            23: "paired counts",
        }[row["no"]]
Path("catalogue.json").write_text(json.dumps(book, ensure_ascii=False, indent=1))
save(
    "panel_index",
    "panel topic title summary scope tools",
    (
        [f"F{p['no']:02}" + v["letter"], p["title"], v["name"], v["cn"], v["mode"], v["tools"]]
        for p in book
        for v in p["panels"]
    ),
)
