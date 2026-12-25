# 绘图参考

[文档首页](../README.zh-CN.md) / 参考手册 · [English](figures.md)

启用 `--report_plots` 时，[报告任务](../../modules/cross_sample/report.nf)调用
[plot_report.py](../../bin/plot_report.py)。可运行的示例见[查看与重绘统计图](../guides/figures.zh-CN.md)。

## 图册输入

独立绘制图册时，必须提供 `--report-data` 和 `--output`。输出位置应为新目录或空目录。
其他 TSV 文件按需提供，有合适的测量记录时才会生成相应图表。
下表中的路径均相对于[本次运行的输出目录](outputs.zh-CN.md)。

| 参数 | 文件 | 图表 ID |
| --- | --- | --- |
| `--report-data` | `report/report_data.json` | `sample_counts`，有完整分层记录时显示各层计数 |
| `--abundance` | `tables/plasmid_abundance.tsv` | `paired`、`accumulation`、`rank`、`heatmap` |
| `--alpha` | `11_diversity/candidate_plasmid_contigs/diversity_metrics.tsv` | `alpha_diversity`，同时提供分组标签 |
| `--beta` | `11_diversity/candidate_plasmid_contigs/bray_curtis_matrix.tsv` | `beta_diversity`，满足分组条件时还会生成 `dispersion` |
| `--welch` | `11_diversity/candidate_plasmid_contigs/differential_abundance.tsv` | `welch_1`、`effects_1`，多个组间比较依次编号 |
| `--deseq2` | `11_diversity/differential_plasmids.tsv` | `deseq2_1`，多个组间比较依次编号 |
| `--correlation` | `12_network/correlation.tsv` | `correlation` |
| `--covariance` | `12_network/covariance.tsv` | `covariance` |

Nextflow 使用 `--manifest` 指定报告任务的输入清单。绘图程序以清单所在目录为基准解析路径。
发布到结果目录的 `report_inputs.json` 旁边可能没有任务暂存的文件。
从发布结果重绘时，建议按上表显式提供文件。同一种输入只传一次。

`--html` 会直接修改刚渲染的 HTML 文件。将图册放在该文件所在目录的子目录中，
便于程序生成相对下载链接。

## 图册文件

流程将图册发布到 `report/figures/`。`index.json` 包含 `simulated`、`figures` 和
`notes`。每张图都有 `id`、`title`、`caption`、`width_mm` 及可下载的 `files`。
图中的简写标签可通过配套表格还原。

| 表格 | 阅读方法 |
| --- | --- |
| `samples.tsv`、`paired.tsv` | 将位置编号对应到样本 ID，比较本地候选数与覆盖度大于零的共享特征数。 |
| `accumulation.tsv`、`prevalence.tsv` | 累积曲线表示无放回抽样时预期观察到的特征数。检出率使用所有样本，平均相对丰度只使用总覆盖度大于零的样本。 |
| `heatmap.tsv` | 行列顺序与图中一致。数值为 log₂(1 + 覆盖度) 按行标准化后的 z 分数。 |
| `coordinates.tsv`、`dispersion.tsv` | 前两个主坐标用于定位样本。离散度使用所有正特征值对应的坐标轴，计算样本到组均值的距离。 |
| `effects_1.tsv` | 根据行号查找该组间比较在输入表中最先出现的至多 20 个有限 Hedges g 估计值。 |
| `correlation_order.tsv`、`covariance_order.tsv` | 根据矩阵位置查找图中的特征。绘图时略去对角线。 |

## 显示限制

- **丰度图**在特征超过 100,000 个或样本与特征组合超过 3,000,000 个时跳过。超过 32 个样本时，`paired` 改用散点图。聚类热图要求 2 至 60 个样本和至少两行有变异的特征，最多展示 30 行。
- **距离图**最多支持 256 个样本。缺失距离保留为缺失值。组内离散度图至少需要两组，每组至少保留两个样本，且不能有未分组样本。该图用于描述组内差异。
- **多样性表和差异表**每个输入文件上限为 32 MiB。**网络矩阵**按输入顺序最多展示前 120 个特征。

这些限制只影响展示。缺图时请结合[完整数值表](outputs.zh-CN.md#队列统计)和图册说明核对原因。

## 单图输入

[plot_table.py](../../bin/plot_table.py)依次接收图形类型、制表符分隔的表格和输出前缀。
图宽可选 `--width 89`（默认）或 `--width 183`，单位为毫米。用 `--caption` 添加简短说明。
表头列名应唯一，绘图数值必须有限。[示例表格](../../examples/statistical_figures/source/)使用模拟数据。

| 类型 | 必需字段和约定 |
| --- | --- |
| `accumulation` | `scope`、`n_samples`、`mean`、`p025`、`p975`。需提供区间上下界。报告导出的 `accumulation.tsv` 使用另一套列名。 |
| `rank` | `rank` 和至少一个以 `_pct` 结尾的比例列。比例大于 0 且不超过 100。 |
| `forest` | `feature`、`g`。可选的 `ci_low` 和 `ci_high` 需同时提供。 |
| `dispersion` | `group` 和一列非负距离，默认列名为 `Bray`。使用报告中的 `dispersion.tsv` 时指定 `--metric PCoA`。 |
| `heatmap` | `feature` 和每个样本一列预先计算的行 z 分数。保留原表顺序。 |
| `paired` | `sample`、`local`、`shared`，样本标签应唯一。 |

[模拟图册](../../examples/statistical_figures/build_atlas.py)有单独的输入数据、
[环境依赖](../../examples/statistical_figures/atlas/requirements.txt)和图版。
其中的模拟区间和置换检验不会自动加入流程报告。
