#!/usr/bin/env python3
"""Draw one publication-sized figure from an already summarized TSV.

This module only draws numbers supplied by the user. Table layouts and examples
are in examples/statistical_figures/README.md. Matplotlib and NumPy are the only dependencies.
"""

import argparse
import csv
import itertools
from pathlib import Path

import matplotlib as mpl
import matplotlib.style
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from PIL import Image

HERE = Path(__file__).resolve().parent
STYLE = HERE / "plasmidsolver.mplstyle"
if not STYLE.is_file():
    STYLE = HERE.parent / "assets" / "plasmidsolver.mplstyle"


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        names = reader.fieldnames or []
        rows = list(reader)
    if not rows or not names or len(names) != len(set(names)):
        raise ValueError(
            "Expected a TSV with unique column names and at least one data row."
        )
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Rows have inconsistent numbers of fields.")
    return {k: np.array([row[k] for row in rows]) for k in names}


def numeric(data, *columns):
    values = np.array([data[k] for k in columns], dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Expected finite values in " + ", ".join(columns))
    return values


def check_unique(names):
    if len(set(names)) != len(names) or not all(s.strip() for s in names):
        raise ValueError("Expected distinct nonempty labels.")


def accumulation(ax, d):
    samples, center, lo, hi = numeric(d, "n_samples", "mean", "p025", "p975")
    if np.any(lo > hi):
        raise ValueError("Lower quantile exceeds upper quantile.")
    for n, group in enumerate(dict.fromkeys(d["scope"])):
        idx = np.flatnonzero(d["scope"] == group)
        idx = idx[np.argsort(samples[idx])]
        if np.any(np.diff(samples[idx]) == 0):
            raise ValueError("Duplicate sample count in " + group)
        (line,) = ax.plot(
            samples[idx], center[idx], ["-", "--", "-.", ":"][n % 4], label=group
        )
        ax.fill_between(
            samples[idx], lo[idx], hi[idx], color=line.get_color(), alpha=0.18, lw=0
        )
    ax.set(xlabel="Samples included", ylabel="Distinct features", ylim=(0, None))
    ax.legend(loc="lower right")


def ranks(ax, d):
    (rank,) = numeric(d, "rank")
    idx = np.argsort(rank)
    cols = [k for k in d if k.endswith("_pct") and not k.startswith("cumulative_")]
    if not cols or len(set(rank)) != len(rank) or min(rank) < 1:
        raise ValueError(
            "Expected positive unique ranks and at least one group_pct series."
        )
    for i, key in enumerate(cols):
        (series,) = numeric(d, key)
        if min(series) <= 0 or max(series) > 100:
            raise ValueError("Log-scale shares must lie in (0, 100].")
        ax.plot(rank[idx], series[idx], ["-", "--", "-.", ":"][i % 4], label=key[:-4])
    ax.set(xlabel="Rank within group", ylabel="Mean relative share (%)", yscale="log")
    ax.minorticks_off()
    ax.yaxis.set_major_formatter(mpl.ticker.StrMethodFormatter("{x:g}"))
    ax.legend(loc="upper right")


def forest(ax, d):
    labels = d["feature"]
    check_unique(labels)
    (estimate,) = numeric(d, "g")
    y = np.arange(len(labels))
    ax.axvline(0, color=".25", ls=":", lw=0.6)
    xlabel = "Hedges g"
    if "ci_low" in d or "ci_high" in d:
        low, high = numeric(d, "ci_low", "ci_high")
        if np.any(low > high):
            raise ValueError("An interval has reversed endpoints.")
        ax.hlines(y, low, high, color=".1", lw=0.65)
        xlabel += " and confidence interval"
    for mask, color, marker in [(estimate >= 0, "C0", "o"), (estimate < 0, "C1", "^")]:
        ax.scatter(
            estimate[mask], y[mask], s=10, lw=0, c=color, marker=marker, zorder=3
        )
    ax.set_yticks(y, labels)
    ax.set(ylim=(len(y) - 0.45, -0.55), xlabel=xlabel)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)


def dispersion(ax, d, metric):
    (x,) = numeric(d, metric)
    if min(x) < 0:
        raise ValueError("Distance must be nonnegative.")
    groups = list(dict.fromkeys(d["group"]))
    values = [x[d["group"] == key] for key in groups]
    ax.boxplot(
        values,
        showfliers=False,
        widths=0.5,
        medianprops={"color": "black"},
        boxprops={"linewidth": 0.55},
        whiskerprops={"linewidth": 0.55},
    )
    rng = np.random.default_rng(9)
    for i, v in enumerate(values):
        ax.scatter(
            i + 1 + rng.uniform(-0.16, 0.16, len(v)),
            v,
            marker="o^sD"[i % 4],
            s=9,
            edgecolor="white",
            lw=0.2,
            zorder=4,
        )
    ax.set_xticks(
        np.arange(1, 1 + len(groups)),
        [f"{k} (n = {len(v)})" for k, v in zip(groups, values)],
    )
    ax.set_ylabel("Distance to group centre (" + metric + ")")


def heatmap(ax, d):
    labels = d["feature"]
    check_unique(labels)
    # Preserve the input order. The optional annotation columns are not z scores.
    columns = [
        k for k in d if k not in {"feature", "prevalence_pct", "mean_depth", "log2fc"}
    ]
    if not columns:
        raise ValueError("Expected at least one sample column.")
    mat = numeric(d, *columns).T
    limit = max(np.abs(mat).max(), 0.01)
    cmap = LinearSegmentedColormap.from_list(
        "contrast", ["#A63B10", "#F3B58C", "#F8F8F7", "#81BFDB", "#004E80"]
    )
    dots = ax.pcolormesh(mat, edgecolor="none", cmap=cmap, vmin=-limit, vmax=limit)
    ax.set_xticks(np.arange(len(columns)) + 0.5, columns, rotation=90)
    ax.set_yticks(np.arange(len(labels)) + 0.5, labels)
    ax.invert_yaxis()
    ax.tick_params(length=0)
    bar = ax.figure.colorbar(dots, ax=ax, pad=0.035, aspect=28, label="Row z-score")
    bar.solids.set_rasterized(False)
    bar.solids.set_edgecolor("face")
    bar.outline.set_linewidth(0.4)


def paired(ax, d):
    labels = d["sample"]
    check_unique(labels)
    x = np.arange(len(labels))
    first, second = numeric(d, "local", "shared")
    ax.vlines(x, first, second, lw=0.55, color=".55")
    ax.scatter(x, first, marker="o", color="C2", s=9, lw=0, label="Local")
    ax.scatter(x, second, marker="s", color="C0", s=9, lw=0, label="Shared")
    ax.set_xticks(x, labels, rotation=90)
    ax.set_ylabel("Features")
    ax.margins(y=0.20)
    ax.legend(ncols=2, loc="upper center")


PLOTS = {
    "accumulation": accumulation,
    "rank": ranks,
    "forest": forest,
    "dispersion": dispersion,
    "heatmap": heatmap,
    "paired": paired,
}


def export(fig, output):
    """Keep physical page dimensions and text, with an opaque 600 dpi RGB preview."""
    fig.set_layout_engine("none")
    output.parent.mkdir(parents=True, exist_ok=True)
    for fmt in ("pdf", "svg"):
        fig.savefig(str(output) + "." + fmt, dpi=600)
    original_dpi = fig.dpi
    try:
        fig.set_dpi(600)
        fig.canvas.draw()
        rgb = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())).convert("RGB")
        rgb.save(str(output) + ".png", dpi=(600, 600))
    finally:
        fig.set_dpi(original_dpi)


def draw(kind, data, output, width=89, metric="Bray", caption=""):
    """Render precomputed values without modifying table order or source files."""
    n = len(next(iter(data.values())))
    height = max(64, 4.2 * n + 22) if kind in ("forest", "heatmap") else 64
    if height > 170:
        raise ValueError("Too many labelled rows. Split the table into smaller panels.")
    with mpl.style.context(str(STYLE)):
        mpl.rcParams["text.parse_math"] = False
        fig = Figure(figsize=(width / 25.4, height / 25.4), layout="constrained")
        canvas = FigureCanvasAgg(fig)
        ax = fig.subplots()
        if caption:
            fig.supxlabel(caption, fontsize=5.6, ha="left", x=0.018)
        if kind == "dispersion":
            dispersion(ax, data, metric)
        else:
            PLOTS[kind](ax, data)
        canvas.draw()
        renderer = canvas.get_renderer()
        for axis in fig.axes:
            box = axis.get_tightbbox(renderer)
            if (
                box.x0 < 0
                or box.y0 < 0
                or box.x1 > fig.bbox.width
                or box.y1 > fig.bbox.height
            ):
                raise ValueError(
                    "Insufficient page space. Shorten labels or increase width."
                )
            for labels in [axis.get_xticklabels(), axis.get_yticklabels()]:
                boxes = [t.get_window_extent(renderer) for t in labels if t.get_text()]
                if any(a.overlaps(b) for a, b in itertools.pairwise(boxes)):
                    raise ValueError(
                        "Overlapping labels. Split the table or use the double column width."
                    )
        export(fig, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=PLOTS)
    parser.add_argument("table", type=Path)
    parser.add_argument("output", type=Path, help="Output filename without extension")
    parser.add_argument("--width", type=int, choices=[89, 183], default=89)
    parser.add_argument(
        "--metric", default="Bray", help="Distance column for dispersion"
    )
    parser.add_argument("--caption", default="", help="Short provenance label")
    args = parser.parse_args()
    try:
        draw(
            args.kind,
            read_table(args.table),
            args.output,
            args.width,
            args.metric,
            args.caption,
        )
    except (OSError, ValueError, KeyError) as err:
        parser.error(str(err))


if __name__ == "__main__":
    main()
