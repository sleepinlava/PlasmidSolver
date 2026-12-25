#!/usr/bin/env python3
"""Render numeric summaries for a PlasmidSolver report. No published-directory discovery."""

import argparse
import base64
import csv
import html
import io
import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.style
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from plot_table import STYLE, dispersion, export, forest, heatmap, paired, ranks
from scipy.cluster.hierarchy import leaves_list, linkage

# A report record contains evidence text for many tasks. Only explicit path
# inputs with these producer and channel names are numerical plot inputs.
CHANNELS = {
    ("STATISTICS_INPUTS", "plasmids"): "abundance",
    ("DIVERSITY", "metrics"): "alpha",
    ("DIVERSITY", "beta"): "beta",
    ("DIFFERENTIAL_ABUNDANCE", "results"): "welch",
    ("DESEQ2", "results"): "deseq2",
    ("FASTSPAR", "correlation"): "correlation",
    ("FASTSPAR", "covariance"): "covariance",
}
MARKER = "<!-- PLASMIDSOLVER_FIGURES -->"


def inputs(manifest):
    if not manifest:
        return {}
    paths = {}
    for record in json.loads(manifest.read_text(encoding="utf-8"))["records"]:
        key = CHANNELS.get((record["producer"], record.get("output")))
        files = record.get("files", [])
        if record["kind"] != "evidence" or key is None or not files:
            continue
        if len(files) != 1 or key in paths:
            raise ValueError(f"Expected one staged file for {key}")
        paths[key] = manifest.parent / files[0]
    return paths


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def ticks(ax, names):
    selected = np.unique(np.linspace(0, len(names) - 1, min(len(names), 12), dtype=int))
    ax.set_xticks(selected, [names[i] for i in selected], rotation=45, ha="right")


def matrix(ax, values, title, *, diverging=False):
    limit = max(0.001, np.nanmax(abs(values)))
    palette = "RdBu" if diverging else "GnBu"
    mesh = ax.pcolormesh(values, cmap=palette, vmin=-limit if diverging else 0, vmax=limit)
    ax.invert_yaxis()
    ax.set_aspect("equal")
    for axis, n in [(ax.xaxis, values.shape[1]), (ax.yaxis, values.shape[0])]:
        pos = np.unique(np.linspace(0, n - 1, min(n, 6), dtype=int))
        axis.set_ticks(pos + 0.5, labels=pos + 1)
    scale = ax.figure.colorbar(mesh, ax=ax, pad=0.035, aspect=25, shrink=0.85)
    scale.solids.set_rasterized(False)
    scale.solids.set_edgecolor("face")
    ax.set_title(title)


def samples(values, ids):
    by_id = {r["sample_id"]: r for r in values}
    if len(by_id) != len(values) or set(by_id) != set(ids):
        raise ValueError("Sample identifiers differ from the current report")
    return [by_id[s] for s in ids]


class Gallery:
    def __init__(self, out, report):
        self.out = out
        out.mkdir(parents=True, exist_ok=True)
        self.items = []
        self.notes = []
        self.report = report
        self.ids = [r["sample_id"] for r in report["samples"]]
        if not self.ids or len(self.ids) != len(set(self.ids)):
            raise ValueError("Expected unique samples in the report")
        self.local = np.array([r["consensus_plasmids"] for r in report["samples"]])
        self.labels = [
            s if len(s) <= 10 and s.isascii() else f"#{i + 1}" for i, s in enumerate(self.ids)
        ]
        if len(set(self.labels)) < len(self.ids):
            self.labels = [f"#{i + 1}" for i in range(len(self.ids))]
        self.groups = np.repeat("All", len(self.ids))
        self.simulated = report.get("platform") == "simulated"
        self.table(
            "samples",
            ["position", "label", "sample_id"],
            ((i + 1, *pair) for i, pair in enumerate(zip(self.labels, self.ids))),
        )

    def table(self, name, header, data):
        with (self.out / f"{name}.tsv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow(header)
            writer.writerows(data)

    def figure(self, nrows=1, ncols=2, height=75, width=None):
        fig = Figure(
            figsize=((width or (89 if ncols == 1 else 183)) / 25.4, height / 25.4),
            layout="constrained",
        )
        FigureCanvasAgg(fig)
        if self.simulated:
            fig.supxlabel("Simulated data", fontsize=5.6, ha="left", x=0.02)
        axes = fig.subplots(nrows, ncols, squeeze=False).flat
        return fig, list(axes)

    def save(self, fig, name, title, caption, tables=()):
        fig.canvas.draw()
        export(fig, self.out / name)
        preview = io.BytesIO()
        fig.savefig(preview, format="png", dpi=170)
        fig.clear()
        self.items.append(
            {
                "id": name,
                "width_mm": round(fig.get_figwidth() * 25.4),
                "title": title,
                "caption": caption,
                "files": [name + "." + ext for ext in ("pdf", "svg", "png")] + list(tables),
                "preview": base64.b64encode(preview.getvalue()).decode("ascii"),
            }
        )

    def summary(self):
        fig, (a, b) = self.figure()
        x = np.arange(len(self.ids))
        circ = np.array([r["circular"] for r in self.report["samples"]])
        tiers = self.report.get("candidate_tiers")
        if tiers and len(tiers) == len(x):
            tier_rows = samples(tiers, self.ids)
            base = np.zeros(len(x))
            for tier, color in zip("ABC", ["#203E63", "#508CB4", "#AED6E0"]):
                count = np.array([r[tier] for r in tier_rows])
                a.bar(x, count, bottom=base, label="Tier " + tier, color=color)
                base += count
            if not np.array_equal(base, self.local):
                raise ValueError("Candidate tier totals differ from report counts")
            a.legend(ncols=3, loc="lower left", bbox_to_anchor=(0, 1.01), borderaxespad=0)
        else:
            a.bar(x, self.local)
        a.set(ylabel="Local candidates", xlabel="Sample")
        b.bar(x, circ, color="C2")
        b.set(ylabel="Circular candidates", xlabel="Sample")
        for ax in (a, b):
            ticks(ax, self.labels)
            ax.yaxis.set_major_locator(mpl.ticker.MaxNLocator(integer=True))
            ax.set_ylim(0, max(1, ax.get_ylim()[1]))
        self.save(
            fig,
            "sample_counts",
            "Sample summary",
            "Counts in report order. Circularity is predictive. Numbered labels refer to samples.tsv.",
            ["samples.tsv"],
        )

    def alpha(self, path):
        by_metric = {}
        for row in rows(path):
            by_metric.setdefault(row["metric"], []).append(row)
        titles = {
            "richness": "Observed richness",
            "shannon": "Shannon diversity",
            "simpson": "Gini–Simpson diversity",
            "pielou": "Pielou evenness",
        }
        if not by_metric:
            self.notes.append("No within-sample metrics were reported.")
            return
        data = {k: samples(by_metric[k], self.ids) for k in titles}
        self.groups = np.array([r.get("group") or "Ungrouped" for r in data["richness"]])
        groups = list(dict.fromkeys(self.groups))
        if len(groups) > 6 or max(map(len, groups)) > 12 or any(not g.isascii() for g in groups):
            self.notes.append(
                "Within-sample metrics pooled for display because group labels exceed the panel."
            )
            self.groups = np.repeat("All", len(self.ids))
        fig, axes = self.figure(2, 2, 126)
        for (k, title), ax in zip(titles.items(), axes):
            v = np.array([float(r["value"]) for r in data[k]])
            dispersion(ax, {"group": self.groups, k: v}, k)
            ax.set_ylabel(title)
        self.save(
            fig,
            "alpha_diversity",
            "Within-sample diversity",
            "Each point is a sample. Boxes span the quartiles, with the median marked and whiskers extending within 1.5 times the interquartile range.",
        )

    def beta(self, path):
        if len(self.ids) > 256:
            self.notes.append(
                "The vector distance matrix is limited to 256 samples. See the complete distance TSV."
            )
            return
        records = samples(list(rows(path)), self.ids)
        dist = np.array(
            [[float(r[s]) if r[s] not in ("NA", "") else np.nan for s in self.ids] for r in records]
        )
        good = (np.isfinite(dist) & ~np.eye(len(dist), dtype=bool)).any(axis=1)
        arr = dist[np.ix_(good, good)]
        if len(arr) < 2 or not np.isfinite(arr).all() or not np.allclose(arr, arr.T):
            self.notes.append(
                "Too few complete samples for the Bray–Curtis plot. Missing distances were not set to zero."
            )
            return
        # Classical multidimensional scaling of the supplied distance matrix.
        d2 = arr**2
        gram = -0.5 * (d2 - d2.mean(0) - d2.mean(1)[:, None] + d2.mean())
        w, v = np.linalg.eigh(gram)
        positive = np.flatnonzero(w > 1.0e-10)[::-1]
        if not len(positive):
            self.notes.append("No positive principal coordinates were available.")
            return
        coords = v[:, positive] * np.sqrt(w[positive])
        fractions = w[positive] / w[positive].sum() * 100
        groups = self.groups[good]
        levels = list(dict.fromkeys(groups))
        fig, (a, b) = self.figure(height=86)
        matrix(a, arr, "Bray–Curtis distance")
        xy = np.zeros((len(arr), 2))
        xy[:, : min(2, len(positive))] = coords[:, :2]
        for i, group in enumerate(levels):
            mask = groups == group
            b.scatter(
                *xy[mask].T, marker="o^sDPv"[i], label=group, s=11, edgecolors="white", lw=0.25
            )
        b.set(
            xlabel=f"PCoA 1 ({fractions[0]:.1f}%)",
            ylabel=f"PCoA 2 ({fractions[1]:.1f}%)"
            if len(positive) > 1
            else "No second positive axis",
        )
        b.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncols=3, borderaxespad=0)
        self.table(
            "coordinates",
            ["sample_id", "PCoA1", "PCoA2"],
            (
                (k, x, y if len(positive) > 1 else "")
                for k, (x, y) in zip(np.array(self.ids)[good], xy)
            ),
        )
        self.save(
            fig,
            "beta_diversity",
            "Between-sample distances",
            f"{len(arr)} samples with measured distances. Percentages use positive eigenvalues only. Matrix indices follow coordinates.tsv.",
            ["coordinates.tsv"],
        )
        if (
            len(levels) > 1
            and all((groups == g).sum() >= 2 for g in levels)
            and "Ungrouped" not in levels
        ):
            distances = np.zeros(len(groups))
            for g in levels:
                mask = groups == g
                distances[mask] = np.linalg.norm(coords[mask] - coords[mask].mean(axis=0), axis=1)
            fig, (a,) = self.figure(ncols=1)
            dispersion(a, {"group": groups, "PCoA": distances}, "PCoA")
            self.table(
                "dispersion",
                ["sample_id", "group", "PCoA"],
                zip(np.array(self.ids)[good], groups, distances),
            )
            self.save(
                fig,
                "dispersion",
                "Within-group spread",
                "Distances to group means on all positive principal coordinates. Descriptive only, without a permutation test.",
                ["dispersion.tsv"],
            )

    def differential(self, path, method):
        fields = (
            ("group1", "group2", "log2fc", "padj")
            if method == "welch"
            else ("group_a", "group_b", "log2_fold_change", "q_value")
        )
        contrasts = {}
        effects = {}
        for r in rows(path):
            ga, gb, x, q = [r[k] for k in fields]
            if x in ("NA", "NaN", "") or q in ("NA", "NaN", ""):
                continue
            x, q = float(x), float(q)
            if np.isfinite(x) and 0 <= q <= 1:
                contrasts.setdefault((ga, gb), []).append((x, q))
                if method == "welch" and r.get("effect_size") not in (None, "", "NA", "NaN"):
                    g = float(r["effect_size"])
                    if np.isfinite(g):
                        effects.setdefault((ga, gb), []).append((r["contig_id"], g, q))
        if not contrasts:
            self.notes.append(f"No finite adjusted results for {method}.")
        for i, ((g1, g2), pairs) in enumerate(contrasts.items(), 1):
            x, q = np.array(pairs).T
            fig, (ax,) = self.figure(ncols=1)
            y = -np.log10(np.maximum(q, 1e-300))
            ax.axhline(-np.log10(0.05), ls="--", lw=0.5, color=".2")
            ax.axvline(0, ls=":", lw=0.5, color=".5")
            for mask, c, mk in [
                (q >= 0.05, ".65", "o"),
                ((q < 0.05) & (x >= 0), "C0", "o"),
                ((q < 0.05) & (x < 0), "C1", "^"),
            ]:
                ax.scatter(x[mask], y[mask], s=9, marker=mk, c=c, edgecolors="white", lw=0.22)
            ax.set(xlabel="log2 fold change", ylabel="−log10(adjusted P)")
            label = "Welch" if method == "welch" else "DESeq2"
            self.save(
                fig,
                f"{method}_{i}",
                f"{label} · {g1} versus {g2}",
                f"{len(x)} finite results. Positive values favour {g1}. The dashed line marks adjusted P = 0.05. Reported zeros are displayed at 300.",
            )

            if (g1, g2) in effects:
                # Input order avoids selecting entries by significance or effect.
                entries = effects[(g1, g2)][:20]
                labels = np.array([f"R{j + 1}" for j in range(len(entries))])
                fig, (effect_ax,) = self.figure(ncols=1, height=max(60, 5 * len(entries) + 18))
                forest(
                    effect_ax, {"feature": labels, "g": np.array([entry[1] for entry in entries])}
                )
                name = f"effects_{i}"
                self.table(
                    name,
                    ["row", "feature", "g", "adjusted_p"],
                    ((k, *v) for k, v in zip(labels, entries)),
                )
                self.save(
                    fig,
                    name,
                    f"Standardized differences · {g1} versus {g2}",
                    f"First {len(entries)} finite estimates in table order. Hedges g is positive for higher means in {g1}. The supplied table has no confidence intervals.",
                    [name + ".tsv"],
                )

    def network(self, path, metric):
        # Read a bounded square in input order to keep dense matrices manageable.
        with path.open(encoding="utf-8-sig") as fp:
            reader = csv.reader(fp, delimiter="\t")
            labels = next(reader)[1:121]
            if len(labels) < 2:
                self.notes.append(f"Too few rows to plot {metric}.")
                return
            selected = {}
            for r in reader:
                if r[0] in labels:
                    selected[r[0]] = [
                        float(v) if v != "NA" else np.nan for v in r[1 : len(labels) + 1]
                    ]
                if len(selected) == len(labels):
                    break
        values = np.array([selected[k] for k in labels])
        np.fill_diagonal(values, np.nan)
        if not np.isfinite(values).any():
            self.notes.append(f"No measured off-diagonal {metric} entries.")
            return
        fig, (ax,) = self.figure(ncols=1, height=87)
        matrix(ax, values, metric.capitalize(), diverging=True)
        self.table(metric + "_order", ["position", "feature"], enumerate(labels, 1))
        self.save(
            fig,
            metric,
            "FastSpar " + metric,
            f"First {len(labels)} features in matrix order. Diagonal omitted. Association does not imply causation.",
            [metric + "_order.tsv"],
        )

    def abundance(self, path):
        pos = {s: i for i, s in enumerate(self.ids)}
        vectors = {}
        n = len(pos)
        for row in rows(path):
            f = row["plasmid_id"]
            if f not in vectors:
                if (len(vectors) + 1) * n > 3_000_000 or len(vectors) >= 100_000:
                    self.notes.append(
                        "Shared table exceeds the in-report plotting limit. Use the published numerical table for separate plots."
                    )
                    return
                vectors[f] = np.full(n, np.nan)
            i = pos[row["sample_id"]]
            value = float(row["coverage"])
            if not np.isnan(vectors[f][i]) or value < 0 or not np.isfinite(value):
                raise ValueError("Invalid or repeated measurement")
            vectors[f][i] = value
        if not vectors:
            self.notes.append("Empty shared feature table. No abundance plots were inferred.")
            return
        a = np.stack(list(vectors.values()))
        if not np.isfinite(a).all():
            raise ValueError("Incomplete shared sample matrix")
        counts = (a > 0).sum(0)
        if n <= 32:
            fig, (ax,) = self.figure(ncols=1, width=89 if n <= 12 else 183)
            paired(ax, {"sample": np.array(self.labels), "local": self.local, "shared": counts})
        else:
            fig, (ax,) = self.figure(ncols=1)
            ax.scatter(self.local, counts, s=8, alpha=0.7)
            ax.set(xlabel="Local candidates", ylabel="Detected shared features")
        self.table("paired", ["sample", "local", "shared"], zip(self.ids, self.local, counts))
        self.save(
            fig,
            "paired",
            "Local and shared counts",
            "Each sample has a local candidate count and a count of shared features with positive coverage. Their identifiers and units differ. This comparison does not measure sensitivity.",
            ["paired.tsv"],
        )
        if not counts.any():
            self.notes.append("All shared coverages are zero. Relative profiles are undefined.")
            return
        if n >= 2:
            fig, (ax, b) = self.figure()
            # Expected number seen in k samples, averaged over all sampling orders.
            # A feature present in m samples remains unseen with probability
            # choose(n-m,k)/choose(n,k). Recurrence avoids large factorials.
            freq = np.bincount((a > 0).sum(1), minlength=n + 1)
            m = np.flatnonzero(freq)
            unseen = np.ones(len(m))
            means = []
            for k in range(1, n + 1):
                unseen *= np.maximum(0, 1 - m / (n - k + 1))
                means.append((1 - unseen) @ freq[m])
            ax.plot(np.arange(1, n + 1), means)
            ax.set(xlabel="Samples included", ylabel="Expected distinct features", ylim=(0, None))
            ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(integer=True))
            threshold = 100 * np.arange(1, n + 1) / n
            retained = freq[:0:-1].cumsum()[::-1]
            b.step(threshold, retained, where="pre", color="C2")
            b.set(xlabel="Minimum prevalence (%)", ylabel="Retained features", ylim=(0, None))
            self.table(
                "accumulation",
                ["samples", "expected_features", "threshold_pct", "retained"],
                zip(range(1, n + 1), means, threshold, retained),
            )
            self.save(
                fig,
                "accumulation",
                "Feature accumulation and prevalence",
                "Expected discovery without replacement over the measured samples. Detection means positive coverage. No extrapolation or confidence bounds.",
                ["accumulation.tsv"],
            )
        valid = counts > 0
        rel = a[:, valid] / a[:, valid].sum(axis=0)
        mean = rel.mean(axis=1) * 100
        hit = mean > 0
        pct = (a > 0).mean(1) * 100
        ordered = np.sort(mean[hit])[::-1]
        fig, (ax, b) = self.figure()
        ranks(ax, {"rank": np.arange(1, len(ordered) + 1), "Cohort_pct": ordered})
        b.scatter(pct[hit], mean[hit], s=8, color="C2", alpha=0.65)
        b.set(
            xlabel="Prevalence (%)", ylabel="Mean relative share (%)", yscale="log", xlim=(-2, 102)
        )
        b.yaxis.set_major_formatter(mpl.ticker.StrMethodFormatter("{x:g}"))
        b.minorticks_off()
        self.table(
            "prevalence",
            ["feature", "prevalence_pct", "mean_relative_pct"],
            zip(vectors, pct, mean),
        )
        self.save(
            fig,
            "rank",
            "Rank and relative share",
            f"Prevalence uses all {n} samples. Mean shares use the {valid.sum()} samples with positive totals. Logarithmic axes omit zero means.",
            ["prevalence.tsv"],
        )
        if n < 2 or n > 60:
            self.notes.append("The labelled heatmap requires 2–60 samples.")
            return
        log = np.log2(1 + a)
        sd = log.std(axis=1, ddof=1)
        pick = np.argsort(-sd, kind="stable")[:30]
        pick = pick[sd[pick] > 1e-12]
        if len(pick) < 2:
            self.notes.append("Too few variable rows for the clustered heatmap.")
            return
        z = (log[pick] - log[pick].mean(1, keepdims=True)) / sd[pick, None]
        oi = leaves_list(linkage(z, method="average", optimal_ordering=True))
        oj = leaves_list(linkage(z.T, method="average", optimal_ordering=True))
        labels = np.array(list(vectors))[pick][oi]
        self.table(
            "heatmap",
            ["feature", *np.array(self.ids)[oj]],
            ([name, *r] for name, r in zip(labels, z[oi][:, oj])),
        )
        # Compact, unique labels keep accession-length text out of the plot.
        fig, (ax,) = self.figure(
            ncols=1, width=89 if n <= 20 else 183, height=max(75, 4 * len(labels) + 33)
        )
        heatmap(
            ax,
            {
                "feature": np.array([f"R{i + 1}" for i in range(len(labels))]),
                **{f"S{i + 1}": z[oi, j] for i, j in enumerate(oj)},
            },
        )
        self.save(
            fig,
            "heatmap",
            "Clustered variable features",
            f"{len(labels)} variable rows by variance of log2(1 + coverage). Row z-scores, Euclidean distance, average linkage. R and S denote row and sample positions in heatmap.tsv.",
            ["heatmap.tsv"],
        )

    def finish(self, report_html=None):
        cards = []
        for item in self.items:
            preview = item.pop("preview")
            title = html.escape(item["title"])
            caption = html.escape(item["caption"])
            links = " · ".join(
                f'<a href="{f}" download>{f if f.endswith(".tsv") else f.split(".")[-1].upper()}</a>'
                for f in item["files"]
            )
            max_width = 510 if item["width_mm"] == 89 else 920
            cards.append(
                f'<figure style="break-inside:avoid;margin:2em auto"><h3>{title}</h3><img alt="{title}" style="display:block;width:100%;max-width:{max_width}px;margin:auto" src="data:image/png;base64,{preview}"><figcaption>{caption}<br>{links}</figcaption></figure>'
            )
        overview = "<h2>Statistical figures</h2>"
        if self.simulated:
            overview += "<p><strong>Simulated data</strong></p>"
        notes = "".join("<li>" + html.escape(t) + "</li>" for t in self.notes)
        if notes:
            overview += f"<ul>{notes}</ul>"
        body = "".join(cards)
        summary = cards[0]
        if len(cards) > 1:
            summary += (
                '<details><summary style="cursor:pointer">View '
                + str(len(cards) - 1)
                + " more statistical figures</summary>"
                + "".join(cards[1:])
                + "</details>"
            )

        page = (
            '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Statistical figures</title><body style="max-width:960px;margin:2em auto;padding:0 1em;font:16px/1.55 sans-serif;color:#152933">'
            + overview
            + body
            + "</body></html>"
        )
        (self.out / "index.html").write_text(page, encoding="utf-8")
        (self.out / "index.json").write_text(
            json.dumps(
                {"simulated": self.simulated, "figures": self.items, "notes": self.notes},
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        if report_html:
            original = report_html.read_text(encoding="utf-8")
            links = (
                html.escape(self.out.relative_to(report_html.parent).as_posix(), quote=True) + "/"
            )
            block = (
                '<section id="statistical-figures">'
                + overview
                + f'<p><a href="{links}index.html">All figures and downloads</a></p>'
                + summary.replace('href="', f'href="{links}')
                + "</section>"
            )
            if MARKER in original:
                result = original.replace(MARKER, block, 1)
            else:
                head, sep, tail = original.rpartition("</body>")
                if not sep:
                    raise ValueError("No HTML body")
                result = head + block + sep + tail
            report_html.write_text(result, encoding="utf-8")


def render(report_data, out, paths, report_html=None):
    report = json.loads(report_data.read_text(encoding="utf-8"))
    with mpl.style.context(str(STYLE)):
        mpl.rcParams["text.parse_math"] = False
        gallery = Gallery(out, report)
        gallery.summary()
        for key in CHANNELS.values():
            if key not in paths:
                continue
            path = paths[key]
            if not path.is_file():
                raise FileNotFoundError(path)
            if (
                key not in ("abundance", "correlation", "covariance")
                and path.stat().st_size > 32 * 1024 * 1024
            ):
                gallery.notes.append(f"{key} table exceeds 32 MiB. Render separately.")
                continue
            try:
                if key in ("welch", "deseq2"):
                    gallery.differential(path, key)
                elif key in ("correlation", "covariance"):
                    gallery.network(path, key)
                else:
                    getattr(gallery, key)(path)
            except (ValueError, KeyError, IndexError, StopIteration, np.linalg.LinAlgError) as exc:
                gallery.notes.append(
                    f"Skipped {key} plot due to incompatible numerical input ({exc})."
                )
        gallery.finish(report_html)
    return gallery.items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--html", type=Path, help="Embed previews in a freshly rendered HTML report."
    )
    parser.add_argument(
        "--manifest", type=Path, help="Use explicitly staged files in the task manifest."
    )
    for name in CHANNELS.values():
        parser.add_argument("--" + name, type=Path, help="Explicit numerical TSV input")
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("Please select an empty output directory.")
    paths = inputs(args.manifest)
    for key in CHANNELS.values():
        if path := getattr(args, key):
            if key in paths:
                parser.error("Duplicate input for " + key)
            paths[key] = path
    result = render(args.report_data, args.output, paths, args.html)
    print(f"Rendered {len(result)} statistical figures in {args.output}")


if __name__ == "__main__":
    main()
