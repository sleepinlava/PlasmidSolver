# 参数参考

[文档首页](../README.zh-CN.md) / 参考手册 · [English](parameters.md)

Nextflow 选项使用单个连字符，如 `-profile`、`-c` 和 `-resume`。
PlasmidSolver 参数使用两个连字符。命令行中的 `--platform assembly` 对应配置文件中的
`params.platform = 'assembly'`。

下表列出常用参数。全部默认值见 [nextflow.config](../../nextflow.config)，
可用工具名和启动校验见 [main.nf](../../main.nf)，资源路径见[安装指南](../getting-started/installation.zh-CN.md)。

## 运行设置

| 参数 | 默认值 | 用途 |
| --- | --- | --- |
| `--samplesheet` | 必填 | 每个样本一行的本地 [TSV 文件](../getting-started/quickstart.zh-CN.md#样本表列) |
| `--platform` | `illumina` | 选择 `illumina`、`ont`、`pacbio_hifi`、`hybrid`、`assembly` 中的一种 |
| `--outdir` | `results/plasmid_analysis` | [输出文件](outputs.zh-CN.md)的根目录 |
| `--report_plots` | `true` | 在报告中嵌入预览并发布[图册](../guides/figures.zh-CN.md)。设为 `false` 跳过绘图，保留上游分析及报告表格。 |
| `--project_name` | `plasmid_analysis` | 报告中显示的项目名 |
| `--publish_dir_mode` | `copy` | Nextflow 发布文件的方式 |
| `--resource_identity_cache` | 启动目录下的 `.nextflow/resource-identity` | [资源标识](../../lib/resource_inputs.nf)缓存目录 |

## 读段处理与组装

| 参数 | 默认值 | 适用范围 |
| --- | --- | --- |
| `--host_reference` | 未设置 | 样本表未指定宿主参考时使用的 FASTA |
| `--run_fastqc` | `false` | Illumina 和混合模式下清洗前后的短读段 |
| `--run_multiqc` | `true` | Illumina、ONT 和混合模式 |
| `--short_read_assembler` | `megahit` | Illumina 还支持 `metaspades` |
| `--hybrid_assembler` | `opera_ms` | 混合模式还支持 `hybridspades` |
| `--polishing_tools` | 空列表 | ONT 可选 `medaka` |

## 候选判定

工具列表可在配置文件中写成列表，也可在命令行中写成逗号分隔的字符串。例如，
`--plasmid_detection_tools 'genomad,platon'` 选择两个检测工具。要清空可选工具列表，
可以在配置文件中使用 `[]`，也可以在命令行中传入空字符串，如 `--plasmid_binning_tools ''`。
所有平台都需要 geNomad 和 `--genomad_db`。

| 参数 | 默认值 | 用途 |
| --- | --- | --- |
| `--plasmid_detection_tools` | `genomad,plasme,plasx,platon` | 参与判定的检测工具 |
| `--consensus_method` | `tiered` | 还支持 `majority_vote`、`intersection`、`single_tool`、`weighted_vote` |
| `--tier_c_short` | `0.975` | 长度小于 1,000 bp 的 C 层分数下限，包含等号 |
| `--tier_c_long` | `0.997` | 长度达到或超过 1,000 bp 的 C 层分数下限，包含等号 |
| `--consensus_weights` | `genomad:0.6,platon:0.15,plasme:0.15,plasx:0.1` | 仅用于 `weighted_vote` |

两个阈值均须为 [0, 1] 范围内的有限数值。各层含义、工具数减少时的判定规则和最终判定字段见
[候选分层](../guides/interpretation.zh-CN.md#候选分层)。使用 PlasX 时，流程会拒绝已停用的 `--plasx_annotations` 参数。

## 其他分析

| 参数 | 默认值 | 适用范围和限制 |
| --- | --- | --- |
| `--plasmid_binning_tools` | 空列表 | 支持 `gplas2`、`mob_recon`（别名 `mob_suite`）、`recycler` |
| `--typing_tools` | `plasmidfinder,mob_typer` | 需要候选序列 |
| `--annotation_tools` | `bakta,amrfinderplus,isescan,integronfinder` | 需要候选序列 |
| `--comparative_tools` | `mmseqs2` | 跨样本序列比较 |
| `--host_prediction_tools` | `metaphlan` | 读段模式下的群落组成分析 |
| `--mag_tools` | 空列表 | 启用时至少需要 `metabat2`、`concoct` 或 `semibin` 中的一个。多个分箱器组合使用时需要显式加入 `das_tool`。 |
| `--host_plasmid_linking` | `false` | 与群落组成分析分别控制，默认方法为 `co_abundance`。 |

- PlasMAAG 已停用。请从旧配置的 `plasmid_binning_tools` 中移除 `plasmaag`，否则流程会在提交任务前退出。可一并删除 `plasmaag_*` 参数。
- gplas2 和 Recycler 需要本次运行中 metaSPAdes 或 hybridSPAdes 生成的兼容组装图。
- `--host_linking_methods` 中的 `sequence` 仅提供探索性的 TETRA 分数。CRISPR 宿主关联尚未实现。
- 可选工具可能需要其他资源，例如 RGI 的 `--card_db`、CheckM2 的 `--checkm2_db` 和 GTDB-Tk 的 `--gtdbtk_db`。

## 队列统计

下列参数适用于读段模式。[队列流程](../../subworkflows/cross_sample.nf)在启动分析前检查样本数或分组数。
即使任务已经启动，过滤后也可能出现数据不足的情况。

| 参数 | 默认值 | 用途 |
| --- | --- | --- |
| `--run_diversity` | `true` | 共享候选片段的多样性分析 |
| `--min_diversity_samples` | `3` | 多样性分析所需的最少样本数 |
| `--run_differential_internal` | `false` | 探索性的组间两两 Welch 检验 |
| `--run_differential_deseq2` | `false` | DESeq2 使用整数计数，模型为 `~ group` |
| `--min_group_replicates` | `3` | 组间比较需要至少两组，此参数规定每组的最少重复数。 |
| `--run_network` | `false` | FastSpar 网络分析 |
| `--network_min_samples` | `20` | 网络分析所需的最少样本数。过滤后仍须满足此样本数要求，且至少保留四个特征。 |

**相关文档** · [统计结果](outputs.zh-CN.md#队列统计) · [排查缺失结果](../guides/interpretation.zh-CN.md#排查缺失结果)
