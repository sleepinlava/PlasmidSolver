# 输出文件

[文档首页](../README.zh-CN.md) / 参考手册 · [English](outputs.md)

以下路径均相对于 `--outdir`，默认根目录为 `results/plasmid_analysis`。
实际生成的目录取决于平台、启用的工具和可用输入。

## 报告

| 路径 | 内容 |
| --- | --- |
| `report/report.html`、`report/report.md` | 样本汇总、适用时的候选分层及各阶段结果概览 |
| `report/figures/index.html`、`report/figures/index.json` | 本次[图册](../guides/figures.zh-CN.md)、图稿清单和跳过原因。默认生成，`--report_plots false` 可关闭 |
| `report/figures/*.{pdf,svg,png,tsv}` | 可编辑矢量图、600 dpi PNG 及部分图的数值或标签对照表 |
| `report/methods.md` | 分析方法与运行时记录 |
| `report/report_data.json` | 机器可读的样本汇总、阶段状态、校验和及任务命令 |
| `report/report_inputs.json` | 本次报告所用的配置与输入记录 |
| `pipeline_info/report.html` | Nextflow 任务执行情况与资源消耗 |
| `pipeline_info/timeline.html` | 任务调度顺序与耗时 |

[报告生成脚本](../../bin/generate_report.R)读取本次运行的记录。`report_data.json`
用 `observed_outputs` 表示有结果记录，用 `provided_input` 表示使用了外部输入（如已有组装），
用 `not_observed` 表示没有记录。输出目录中上一次运行留下的文件不会计入本次报告。

HTML 报告内嵌预览，Markdown 报告提供图册链接。移动报告时请将 `figures/`
保留在两个文件的同级目录。各图的配套表格见[绘图参考](figures.zh-CN.md#图册文件)。

## 按阶段查找文件

| 目录 | 内容 |
| --- | --- |
| `00_input_validation/`、`01_qc/` | 输入转换、读段质控和宿主读段去除 |
| `02_assembly/`、`03_assembly_qc/` | 组装、质量评估、覆盖度和可选的抛光结果 |
| `04_plasmid_detection/` | 各工具预测、共识和结构表 |
| `05_plasmid_binning/` | [可选的质粒分箱](../guides/workflow.zh-CN.md#可选的质粒分箱)结果。使用默认配置时，新输出目录下不会生成此目录。 |
| `06_plasmid_typing/` | 候选片段的分型结果 |
| `07_host_prediction/` | 群落组成、可选的 MAG 分析及宿主关联证据 |
| `08_annotation/`、`09_comparative_genomics/` | 功能注释和序列比较 |
| `10_abundance/`、`tables/` | 样本定量、共享参考和队列表格 |
| `11_diversity/`、`12_network/` | 满足条件时生成的多样性、差异分析和网络结果 |

## 候选文件

以下文件位于 `04_plasmid_detection/` 下。将 `S1` 换成样本表中的 ID。

| 文件 | 每条记录的含义 |
| --- | --- |
| `consensus/S1.plasmid_predictions.tsv` | 单个工具的预测 |
| `consensus/S1.plasmid_consensus.tsv` | 一条 contig 的判定，分层模式覆盖全部输入 contig |
| `consensus/S1.plasmid_contigs.fasta` | 满足 `plasmid_call = plasmid` 的候选序列 |
| `structure/S1.plasmid_structure.tsv` | 入选片段的结构证据，包括 `is_circular` |

联合使用 `sample_id` 和 `contig_id` 定位样本内的片段。
[报告解读指南](../guides/interpretation.zh-CN.md)演示如何用这些文件核对样本汇总。

## 共享丰度

下列文件只在提供读段时生成。在 `10_abundance/shared_reference/catalogue/` 下，
`reference.fasta` 保存共享序列，`sources.tsv` 记录本地 ID 与共享 ID 的对应关系，
`features.tsv` 标记候选特征，`samples.tsv` 记录各样本的输入状态。
`manifest.json` 保存共享参考的定义与文件校验和。

| 文件 | 内容 |
| --- | --- |
| `tables/contig_abundance.tsv` | 所有共享特征，按 `contig_id` 和 `sample_id` 定位 |
| `tables/plasmid_abundance.tsv` | 同一批测量中的候选子集，按 `plasmid_id` 和 `sample_id` 定位 |
| `tables/sample_states.tsv` | 每个样本的特征数、比对计数总和及 `quantification_status` |
| `tables/method.json` | 比对工具、过滤条件、计数单位和参考定义 |
| `tables/statistics_inputs/validation.json` | 统计分析输入表的校验摘要与文件校验和 |

两张丰度表都使用共享特征 ID。`coverage`、`tpm` 和 `rpkm` 描述丰度。
`raw_count` 统计符合条件的主比对记录。双端读段的两端分别计数。

| `quantification_status` | 含义 |
| --- | --- |
| `empty_catalogue` | 整个共享参考中没有特征 |
| `measured_zero` | 共享参考中有特征，但本样本在全部特征上的有效比对数为零 |
| `measured` | 本样本在完整参考上有有效比对，其中落在候选特征上的记录仍可能为零 |

[输入校验脚本](../../bin/validate_statistics_inputs.py)要求每个预期的样本与特征组合都有测量记录。
缺少记录会导致校验失败，实测为零则是有效记录。

## 队列统计

多样性和内部差异分析使用共享候选片段表。每个特征代表一种序列。
一个完整质粒可能由多条片段组成，同一家族也可能包含多种序列。样本数限制见[队列统计参数](parameters.zh-CN.md#队列统计)。

| 目录 | 文件 |
| --- | --- |
| `11_diversity/candidate_plasmid_contigs/` | `diversity_metrics.tsv`、`bray_curtis_matrix.tsv`、`diversity_status.json` 和可选的 `differential_abundance.tsv` |
| `11_diversity/` | 可选的 DESeq2 结果 `differential_plasmids.tsv` 及模型状态 `deseq2_status.tsv` |
| `12_network/` | 准备步骤生成 `network_status.json` 和 `fastspar_input.tsv`。满足条件时还会生成 `correlation.tsv` 和 `covariance.tsv`。 |

Bray–Curtis 使用各样本按总覆盖度归一化后的比例。涉及总覆盖度为零的样本时，距离记为 `NA`。
`input_table_md5` 是测量表的校验和，共享参考另有独立清单。内部 Welch 检验用于探索性分析，
无法校正混杂因素或重复测量带来的影响。

## 批次汇总

各次运行分别保存输出。参见[批次核对指南](../guides/batches.zh-CN.md)。

**相关文档** · [排查缺失结果](../guides/interpretation.zh-CN.md#排查缺失结果) · [工作流](../guides/workflow.zh-CN.md)
