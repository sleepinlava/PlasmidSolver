# 查看与重绘统计图

[文档首页](../README.zh-CN.md) / 使用指南 · [English](figures.md)

打开 `report/report.html` 的 **Statistical figures** 区域查看样本汇总图。
展开该区域可以浏览其余图表，点击 **All figures and downloads** 可进入
`report/figures/index.html`。预览支持离线查看。分享报告时，请一并保留同级的
`figures/` 目录，方便读者下载原图。

## 试用模拟数据

无需运行 Nextflow 就能体验绘图功能。在仓库根目录执行下列命令，使用 Python 3.10
或更高版本，并准备 NumPy、SciPy、Matplotlib 和 Pillow。
[报告环境](../../envs/r_analysis.yml)已包含这些依赖。

示例使用仓库中的 [24 个模拟样本](../../examples/statistical_figures/atlas/fixtures/)。
输出位置请选择新目录或空目录。

```bash
d=examples/statistical_figures/atlas/fixtures
python3 bin/plot_report.py \
    --report-data "$d/report/report_data.json" \
    --abundance "$d/tables/plasmid_abundance.tsv" \
    --output results/figure-demo
```

打开 `results/figure-demo/index.html`，可以看到 **Simulated data** 标记和五张图，
分别展示样本计数、本地与共享计数、特征累积、相对丰度和聚类热图。

## 比较本地与共享计数

![24 个模拟样本的配对计数，其中 X01 的本地计数为 46，共享计数为 98。](assets/paired-counts.png)

每条竖线连接同一样本的两个计数。查看 `results/figure-demo/paired.tsv` 的第一条数据，
可以看到样本 `X01` 的两个数值。

| 列名 | 数值 | 统计对象 |
| --- | ---: | --- |
| `local` | 46 | 从本样本组装中选出的候选片段 |
| `shared` | 98 | 在共享参考中，本样本覆盖度大于零的不同候选特征 |

共享特征可能来自其他样本，相同序列也可以共用一个 ID。
两个计数的差值不能用来估计漏检的质粒数。详见[单样本片段与共享特征的对应关系](interpretation.zh-CN.md#从单样本片段到共享特征)。

## 重绘单张图

将导出的表格交给 [plot_table.py](../../bin/plot_table.py)。
最后一个位置参数是输出文件名前缀，再次使用相同前缀会覆盖对应的三个文件。

```bash
python3 bin/plot_table.py paired results/figure-demo/paired.tsv \
    results/plots/paired-demo --width 183 --caption "Simulated data"
```

命令会在 `results/plots/` 下生成 `paired-demo.pdf`、`paired-demo.svg` 和
`paired-demo.png`。矢量文件保留文本，PNG 为 600 dpi 的 RGB 图像。
另外五种图形所需的列见[单图输入](../reference/figures.zh-CN.md#单图输入)。

## 使用已完成的运行结果

只提供本次运行的 `report_data.json` 即可重绘样本计数图。
要增加其他图，请显式传入同一次运行的[数值表](../reference/figures.zh-CN.md#图册输入)。
下例使用读段模式生成的共享丰度表。

```bash
run=results/run1
python3 bin/plot_report.py --report-data "$run/report/report_data.json" \
    --abundance "$run/tables/plasmid_abundance.tsv" \
    --output results/run1-figures
```

仅提供组装时，省略 `--abundance`。绘图程序只读取指定的输入。
未传入 `--html` 时，原报告保持不变。

## 图表缺失时如何排查

1. 查看 `report/report_inputs.json` 中的 `settings.report_plots`。默认值为 `true`。启动 Nextflow 时传入 `--report_plots false` 会保留表格并跳过图册生成。
2. 确认上游分析是否产出相应表格。上游步骤被跳过时，绘图程序收不到输入，图册中也可能没有该项说明。
3. 查看 `report/figures/index.json` 的 `notes`，检查缺失值、空表和[显示限制](../reference/figures.zh-CN.md#显示限制)。若目录中留有旧文件，以本次清单为准。

**相关文档** · [绘图参考](../reference/figures.zh-CN.md) · [模拟图册与绘图示例](../../examples/statistical_figures/README.md)
