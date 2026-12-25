# PlasmidSolver 统计图

## 流程报告

Nextflow 的 `REPORT` 步骤默认调用 [plot_report.py](../../bin/plot_report.py)，只使用同一任务中的 `report_data.json` 和本次运行显式传入的数值表。绘图不会读取既有发布目录，也不会用示例数据填补未运行的分支。模拟图册及其输入与正式报告分开存放。单独调用 `generate_report.R` 仍可生成原先的表格版。

- 在 `report/report.html` 查看样本计数。展开后可查看其他统计图，离线预览不依赖外部网站。下载原图时请保留 `figures/` 目录。
- `report/figures/index.html` 提供完整浏览和下载，`index.json` 列出**当前运行**生成的图及跳过原因。若重复使用同一输出目录，请以当前报告链接为准。
- 图稿包含单栏 89 mm 或双栏 183 mm 的 PDF、SVG 和 600 dpi RGB PNG。样本、热图行号及矩阵位置等对照表随图导出。
- 使用 `--report_plots false` 可关闭自动绘图。绘图开关不改变上游分析的选择。Conda 和 Docker 声明已加入绘图依赖。已有自建镜像需重建 `runner`、`r-analysis` 两个目标，详见 [Docker 指南](../../containers/README.zh-CN.md)。

| 本次传入的结果 | 自动生成的图 |
| --- | --- |
| 当前报告的样本计数 | 本地候选数和环状标记数，分层齐全时展示各层占比对应的计数 |
| 共享定量表 | 两种计数的配对图、特征累积、检出率阈值、丰度排序和聚类热图 |
| 多样性和距离表 | 四项样本内多样性、Bray–Curtis 距离矩阵和 PCoA。组别及样本量合适时增加组内离散度 |
| Welch 或 DESeq2 表 | 按方法和组别组合分别绘制火山图。Welch 表另展示前 20 个有限的 Hedges g 点估计 |
| FastSpar 数值矩阵 | 相关与协方差热图，使用原矩阵顺序中前 120 个特征，忽略对角线 |

报告只显示已有结果及描述性汇总。特征累积线使用无放回抽样的期望值。组内离散度使用正主坐标轴空间中到组均值的距离。真实报告不会自动运行示例中的 bootstrap、PERMANOVA 或 PERMDISP，也不会把模拟置信区间套在真实数值上。分组信息来自多样性表，缺少分组时按全队列显示。空表、零总量与缺测距离分别处理。

为保持标签可读并限制报告的资源开销，大于 32 份样本的配对图改用散点图。热图最多显示 60 份样本和 30 个高变特征，PCoA 与距离矩阵最多 256 份样本。共享表超过 300 万个测量或 10 万个特征时跳过该组图。其余多样性和差异表的单表上限为 32 MiB，跳过原因写入图册。统计表原件不受影响。

## 从已有的数值表生成图册

在仓库根目录执行。需要 Python、NumPy、SciPy、Matplotlib 和 Pillow。可以只传入 `--report-data` 和新的空输出目录，其他输入按需提供。示例选用随项目提供的模拟表，图上保留模拟标识。

```bash
d=examples/statistical_figures/atlas/fixtures
s="$d/11_diversity/candidate_plasmid_contigs"
python3 bin/plot_report.py --report-data "$d/report/report_data.json" \
  --abundance "$d/tables/plasmid_abundance.tsv" \
  --alpha "$s/diversity_metrics.tsv" --beta "$s/bray_curtis_matrix.tsv" \
  --welch "$s/differential_abundance.tsv" \
  --deseq2 "$d/11_diversity/differential_plasmids.tsv" \
  --correlation "$d/12_network/correlation.tsv" \
  --covariance "$d/12_network/covariance.tsv" \
  --output results/figure_demo
```

## 重建包含 92 个面板的模拟图册

[示例脚本](build_atlas.py) 和 [模拟输入](atlas/fixtures/) 仅用于视觉检查。共有 24 个模拟样本、120 个匿名特征、23 张组合图和 12 张另排的单栏图。F01–F17 涵盖默认与可选分支，其中部分上游场景为独立模拟汇总。F18–F23 包括累积曲线、丰度分布、效应量、置换检验、聚类热图和配对统计。统计设计、引用和固定情景见 [参考文献](atlas/references.json) 及生成后的 `legends.md`。

依赖见 [Python 依赖表](atlas/requirements.txt)，另需 R、vegan、permute。整册导出需 Poppler 的 `pdftoppm` 与 `pdffonts`、Liberation Sans、Droid Sans Fallback 和 HarmonyOS Sans SC Bold。仅需要英文图稿时可传 `--figures-only` 跳过合订、HTML 及整册验证。若有旧版的 01.png 至 17.png，可用 `--previous 旧版目录` 启用前后对照。

```bash
python3 examples/statistical_figures/build_atlas.py --outdir results/statistical_atlas
```

图稿在 `figures/`、`single/` 下。完整导出还包含 `index.html`、`output/pdf/Atlas.pdf`、`source/panel_index.tsv` 和 `checks/exports.tsv`。示例保留固定的两组设计，与生产绘图入口互不依赖。

## 从汇总表重绘单图

这里有六种可独立使用的 Matplotlib 图形和一组**模拟** TSV。以下命令从项目根目录执行。脚本只绘制给定数值，按列名读取表格。需要 Python 3.10+、NumPy、Pillow、Matplotlib 3.7+，图中文字使用拉丁字符。示例命令保留模拟数据标记，结果写到指定前缀的 PDF、SVG 和 600 dpi PNG，重跑会覆盖同名前缀的图稿。

```bash
python3 bin/plot_table.py accumulation examples/statistical_figures/source/F18_accumulation.tsv results/plots/accumulation --caption "Simulated data"
python3 bin/plot_table.py rank examples/statistical_figures/source/F19_ranks.tsv results/plots/rank --caption "Simulated data"
python3 bin/plot_table.py forest examples/statistical_figures/source/F20_effects.tsv results/plots/effect --caption "Simulated data"
python3 bin/plot_table.py dispersion examples/statistical_figures/source/F21_dispersion.tsv results/plots/distance --metric Bray --caption "Simulated data"
python3 bin/plot_table.py heatmap examples/statistical_figures/source/F22_heatmap.tsv results/plots/heatmap --width 183 --caption "Simulated data"
python3 bin/plot_table.py paired examples/statistical_figures/source/F23_match.tsv results/plots/paired --caption "Simulated data"
```

### 输入约定

| 子命令 | TSV 必需字段 | 如何阅读 |
| --- | --- | --- |
| `accumulation` | `scope, n_samples, mean, p025, p975` | 每个系列按样本数排序。色带为传入的两个分位数。本例为 2,000 次随机排序的范围 |
| `rank` | `rank` 和一个或多个以 `_pct` 结尾的比例列 | 对数纵轴要求数值大于 0 且不超过 100。忽略 `cumulative_` 前缀的列。各组的同一名次不一定是同一个特征 |
| `forest` | `feature, g`，可成对提供 `ci_low, ci_high` | Hedges g 及预先算好的置信区间。省略区间时只显示点估计。示例为 X 减 Y 的标准化效应和逐特征 95% bootstrap 区间。点形与颜色区分方向 |
| `dispersion` | `group` 和一个距离列 | 通过 `--metric` 指定距离列，默认 `Bray`。各点为一个样本，箱体为四分位距，横线为中位数，须延伸到 1.5 倍四分位距内的最远观测值 |
| `heatmap` | `feature` 后接若干样本列 | 已按行标准化的数值。保留传入顺序，对称色阶，忽略 `prevalence_pct, mean_depth, log2fc` 三个附加列。图册中的聚类树和边栏另由图册脚本绘制 |
| `paired` | `sample, local, shared` | 每条竖线连接同一个样本的两个计数。示例数据预设本地记录属于共享检出集合 |

表头按制表符分隔。所有绘图数值需为有限数。区间估计、检验和行标准化由数据提供者事先完成，脚本不根据标签猜测统计模型。示例来自两组各 12 个模拟样本，与研究数据无关。F20 按模拟设计展示 20 项，F22 选用方差最高的 30 行。

## 版面和字体

脚本优先读取同目录的 `plasmidsolver.mplstyle`，在项目内使用 `assets/plasmidsolver.mplstyle`。默认宽 89 mm，`--width 183` 使用双栏宽度。热图与森林图按行数调整高度，超过 170 mm 或刻度相撞时提示拆图。保留原尺寸，不用紧裁切重新计算图宽。图稿采用 Arial、Helvetica、Liberation Sans 或 DejaVu Sans 中可用的字体。SVG 编辑环境也需要对应字体。

其他 Matplotlib 脚本可在项目根目录直接使用样式。

```python
import matplotlib.pyplot as plt

with plt.style.context("assets/plasmidsolver.mplstyle"):
    fig, ax = plt.subplots(figsize=(89 / 25.4, 62 / 25.4), layout="constrained")
    ax.plot([1, 2, 3], [5, 8, 9], marker="o")
    ax.set(xlabel="Samples", ylabel="Observed features")
    fig.savefig("example.pdf")
```

尺寸和文字层级参考 [Nature 的分栏及导出说明](https://research-figure-guide.nature.com/figures/building-and-exporting-figure-panels/) 与 [图形规范](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/)。字体可用性、标签长度与最终排版会影响效果，请核对成稿。
