# Read and redraw statistical figures

[Documentation](../README.md) / Guides · [简体中文](figures.zh-CN.md)

Open **Statistical figures** in `report/report.html` for the sample summary.
Expand the section to see the other plots, or choose **All figures and downloads**
to open `report/figures/index.html`. The previews work offline. Keep the
`figures/` directory beside the report when sharing the downloads.

## Try the example

You can explore the report without running Nextflow. From the repository
root, use Python 3.10 or later with NumPy, SciPy, Matplotlib and Pillow.
The [report environment](../../envs/r_analysis.yml) includes these dependencies.

This example uses [simulated tables](../../examples/statistical_figures/atlas/fixtures/)
for 24 samples. Choose a new or empty output directory.

```bash
d=examples/statistical_figures/atlas/fixtures
python3 bin/plot_report.py \
    --report-data "$d/report/report_data.json" \
    --abundance "$d/tables/plasmid_abundance.tsv" \
    --output results/figure-demo
```

Open `results/figure-demo/index.html`. You should see **Simulated data** and
five figures covering sample counts, local and shared counts, accumulation,
relative abundance and a clustered heatmap.

## Compare local and shared counts

![Paired counts for 24 simulated samples. For X01, the local count is 46 and the shared count is 98.](assets/paired-counts.png)

Each line connects two counts for the same sample. In the first row of
`results/figure-demo/paired.tsv`, sample `X01` has two different totals.

| Column | Value | What it counts |
| --- | ---: | --- |
| `local` | 46 | Candidate contigs selected in the sample's own assembly |
| `shared` | 98 | Distinct candidate features with positive coverage in that sample on the shared reference |

A shared feature can originate in another sample. Identical sequences can
also share an ID. The difference between these counts cannot tell you how
many plasmids were missed. See [how IDs map across samples](interpretation.md#from-contig-to-shared-feature).

## Redraw one figure

Use the exported table as input to [plot_table.py](../../bin/plot_table.py).
The final positional argument is a filename prefix. Reusing it overwrites
the three files with that prefix.

```bash
python3 bin/plot_table.py paired results/figure-demo/paired.tsv \
    results/plots/paired-demo --width 183 --caption "Simulated data"
```

The command writes `paired-demo.pdf`, `paired-demo.svg` and `paired-demo.png`
under `results/plots/`. The vector files retain text. The PNG is RGB at
600 dpi. See [single-figure inputs](../reference/figures.md#single-figure-inputs)
for the other five table layouts.

## Use a completed run

For a fresh gallery of sample counts, pass the run's `report_data.json`.
For more plots, supply [numerical tables](../reference/figures.md#gallery-inputs)
from that same run. This example adds the shared table from a read-based run.

```bash
run=results/run1
python3 bin/plot_report.py --report-data "$run/report/report_data.json" \
    --abundance "$run/tables/plasmid_abundance.tsv" \
    --output results/run1-figures
```

For an assembly-only run, omit `--abundance`. The renderer uses only the
specified inputs. It leaves the original report unchanged unless you pass
`--html`.

## If a figure is missing

1. Check `report/report_inputs.json` for `settings.report_plots`. The default is `true`. Passing `--report_plots false` to Nextflow keeps the tables and skips gallery generation.
2. Check whether the upstream analysis produced the relevant table. A skipped analysis supplies no input and may have no entry in the gallery notes.
3. Read `notes` in `report/figures/index.json` for missing values, empty inputs or [display limits](../reference/figures.md#display-limits). Use the current inventory if the output directory contains files from an earlier run.

**See also** · [Figure reference](../reference/figures.md) · [Synthetic atlas and plotting examples (Chinese)](../../examples/statistical_figures/README.md)
