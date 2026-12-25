# 工作流与平台支持

[文档首页](../README.zh-CN.md) / 使用指南 · [English](workflow.md)

跨样本比较丰度需要提供读段。已有组装、主要关心分类、结构和注释时，可以选择
`assembly`。两条路径都会生成按样本汇总的分析报告。

## 数据流向

图中展示主要的数据依赖。虚线表示只有读段模式才会使用的队列分析输入。
Nextflow 可以并行调度互不依赖的任务。

```mermaid
flowchart TD
    R["测序读段"] --> A["读段处理与组装"]
    A --> C["各样本的 contig"]
    F["已有组装 FASTA"] --> C
    C --> Q["组装评估"]
    C --> D["候选判定与证据"]
    D --> T["分型、注释和序列比较"]
    A -.-> M["共享参考与读段比对"]
    D -.-> M
    M --> S["丰度表与队列统计"]
    Q --> H["分析报告"]
    D --> H
    T --> H
    S --> H
```

## 平台差异

| 模式 | 读段处理 | 组装 | 共享定量使用的读段 |
| --- | --- | --- | --- |
| [`illumina`](../../subworkflows/illumina.nf) | fastp，可选 FastQC | MEGAHIT 或 metaSPAdes | 短读段 |
| [`ont`](../../subworkflows/ont.nf) | NanoPlot 和 Filtlong | metaFlye，可选 Medaka 抛光 | ONT 长读段 |
| [`pacbio_hifi`](../../subworkflows/pacbio_hifi.nf) | HiFiAdapterFilt | hifiasm-meta | HiFi 长读段 |
| [`hybrid`](../../subworkflows/hybrid.nf) | 分别处理短读段和 ONT 长读段 | OPERA-MS 或 hybridSPAdes | 仅短读段 |
| [`assembly`](../../subworkflows/assembly.nf) | 跳过 | 用户提供的 FASTA | 无 |

Dorado 将 POD5 转为 FASTQ，SAMtools 将 BAM 转为 FASTQ。提供宿主参考后，
流程会在组装前去除宿主读段。Illumina、ONT 和混合模式默认使用 MultiQC 汇总质控报告。
HiFi 流程没有接入 MultiQC。

## 单样本结果

QUAST 评估组装质量。[检测流程](../../subworkflows/plasmid_detection.nf)记录工具预测，
汇总为逐条 contig 的判定，并检查候选片段的结构。默认策略会对候选片段进行[证据分层](interpretation.zh-CN.md#候选分层)。

非空的候选 FASTA 进入[分型与注释](../../subworkflows/plasmid_downstream.nf)。
默认由 PlasmidFinder 和 MOB-typer 进行分型，由 Bakta、AMRFinderPlus、ISEScan 和
IntegronFinder 完成注释。[序列比较流程](../../subworkflows/comparative.nf)默认使用
MMseqs2 对多个样本的候选序列聚类。

## 可选的质粒分箱

[`--plasmid_binning_tools`](../reference/parameters.zh-CN.md#其他分析) 默认为空列表。
启用分箱后，各工具在 `05_plasmid_binning/` 下分别输出结果。共识判定和共享丰度表仍以 contig 为单位。

| 工具 | 输入 | 输出子目录 |
| --- | --- | --- |
| MOB-recon（`mob_recon`，别名 `mob_suite`） | 各平台生成的非空候选 FASTA | `mob_recon/` |
| gplas2（`gplas2`） | 本次运行中 metaSPAdes 或 hybridSPAdes 生成的 GFA 图 | `gplas2/` |
| Recycler（`recycler`） | 本次运行中上述组装器生成的 FASTG 图和双端短读段 | `recycler/` |

可以保留历史运行生成的 PlasMAAG 文件。对照[批次核对指南](batches.zh-CN.md)检查新旧报告。

## 队列结果

提供读段时，可以从两个角度查看丰度。

- [单样本丰度](../../subworkflows/plasmid_abundance.nf)使用本样本的候选序列作为参考。
- [共享定量](../../subworkflows/shared_quantification.nf)汇集所有样本的组装，在同一套参考上重新比对各样本的读段。即使某个样本没有本地候选，也会保留其样本记录。

共享参考会合并完全相同或互为反向互补的序列。MMseqs2 聚类单独用于序列比较。
具体例子见[从单样本片段到共享特征](interpretation.zh-CN.md#从单样本片段到共享特征)。

仅提供组装时会跳过读段质控、覆盖度、丰度、宏基因组组装基因组（MAG）分析、宿主关联和丰度统计。
其他平台的可选分析及样本数要求见[参数参考](../reference/parameters.zh-CN.md)。

## 报告与图表

报告汇总各样本的候选数和已启用分支的输出。
[统计图册](figures.zh-CN.md)使用这些计数以及本次运行生成的数值表。
关闭绘图不会改变上游分析。如果样本分散在多个批次，可参考[批次核对指南](batches.zh-CN.md)。

**下一步** · [解读结果](interpretation.zh-CN.md) · [查找输出文件](../reference/outputs.zh-CN.md)
