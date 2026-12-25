# 解读 PlasmidSolver 报告

[文档首页](../README.zh-CN.md) / 使用指南 · [English](interpretation.md)

先打开输出目录中的 **`report/report.html`** 查看各样本的分析摘要。
另一个同名文件 `pipeline_info/report.html` 用于检查 Nextflow 任务执行情况和资源消耗。

**Statistical figures** 中的样本汇总图按报告顺序排列。
如果横轴显示编号，可在 `report/figures/samples.tsv` 中查找对应的样本 ID。
[配对图](figures.zh-CN.md#比较本地与共享计数)将下文介绍的两种计数放在一起展示。

## 核对一个样本的候选数

假设 HTML 报告中样本 `S1` 的 `consensus_plasmids` 为 3。打开
`04_plasmid_detection/consensus/S1.plasmid_consensus.tsv`，查看
`plasmid_call` 列。下表以四条虚构的 contig 为例，仅列出核对时需要的字段。

| `contig_id` | `plasmid_count` | `candidate_tier` | `plasmid_call` |
| --- | ---: | --- | --- |
| c1 | 3 | A | plasmid |
| c2 | 2 | B | plasmid |
| c3 | 1 | C | plasmid |
| c4 | 2 | not_selected | not_selected |

其中三行满足 `plasmid_call = plasmid`，对应 `S1.plasmid_contigs.fasta` 中的三条记录。
`plasmid_count` 表示**单条 contig** 得到的支持票数，整列相加得到的是总票数。

## 候选分层

默认的 `tiered` 策略为每条输入 contig 记录一个层级。示例中 c2 和 c4 同样得到两票，
区别在于 c2 的支持工具包含 PLASMe，c4 的支持工具不包含 PLASMe。

| `candidate_tier` | 默认四工具组合下的判定条件 |
| --- | --- |
| `A` | 至少三个工具支持。 |
| `B` | 恰好两个工具支持，其中包括 PLASMe。 |
| `C` | 仅 PLASMe 支持，证据来自 Transformer，且有效的原始分数达到相应长度的阈值。 |
| `not_selected` | 未满足任何入选条件。 |

核对 C 层时，将 `plasme_source_score` 与 `tier_c_threshold` 比较。长度小于 1,000 bp 时默认阈值为
0.975，长度达到或超过 1,000 bp 时为 0.997，等于阈值也满足分数条件。还需检查
`plasme_evidence`。仅有 BLASTn 证据、分数缺失、非有限或超出 [0, 1] 时均无法进入 C 层。
A、B 层只看支持票。

这两个阈值来自 gut_v3 模拟数据上的内部调参，不能解释为校准后的概率。
候选判定、环状结构和预测宿主关联分别提供不同的证据，单凭其中一项无法确认质粒完整性或宿主归属。

### 请求方法与实际方法不同

对照 `requested_method` 和 `consensus_method`。请求 `tiered` 时，如果只配置两个或三个工具，
实际采用严格多数票。两个工具时必须两票都支持。只有 geNomad 时使用 `single_tool`。

工具结果不一致时，先查看 `active_tools`、`unknown_tools` 和 `evidence_status`。
已配置的工具缺少某条判定时，不贡献支持票，仍计入分母。某条 contig 没出现在阳性列表里时，
该项记作未知。兼容字段 `combined_prediction` 在分层模式下与分层判定相同，在其他模式下保留严格多数结果。
所有模式都以 **`plasmid_call`** 为最终判定。

## 从单样本片段到共享特征

使用读段时，可以通过[共享目录](../reference/outputs.zh-CN.md#共享丰度)找到对应关系。

1. 在 `10_abundance/shared_reference/catalogue/sources.tsv` 中同时匹配 `S1` 和 `c2`，记下这一行的 `feature_id`。
2. 在 `features.tsv` 中查找该 ID。完全相同或互为反向互补的序列共用一个 ID。只要有一个来源样本将它选为候选，该特征就会进入候选子集。
3. 在 `tables/plasmid_abundance.tsv` 的 `plasmid_id` 列中查找同一个 ID，按 `sample_id` 比较各行。

如果样本 S2 中相同的序列用了另一个名字，共享目录里仍然只有一个特征。
丰度表会为每个样本保留一行，包括实测为零的情况。因此，即使某个样本自身没有候选片段，
也可能有来自其他样本的候选特征的测量记录。

## 排查缺失结果

| 现象 | 检查方法 |
| --- | --- |
| 候选 FASTA 为空 | 核对 `plasmid_call` 和样本汇总。零条入选可以是有效结果，此时依赖候选序列的下游任务没有输入。 |
| 有数值表却找不到对应图表 | 检查[绘图开关和图册说明](figures.zh-CN.md#图表缺失时如何排查)。 |
| 某阶段显示 **No output recorded**（JSON 中为 `not_observed`） | 对照 `report/report_inputs.json` 和[工作流](workflow.zh-CN.md)。该标记表示清单中没有这一阶段的输出记录。 |
| 缺少丰度表 | 先检查平台。`assembly` 没有读段。若使用读段模式，再检查 `tables/sample_states.tsv` 和 Nextflow 日志。 |
| 没有多样性或网络分析结果 | 检查对应开关和[样本数要求](../reference/parameters.zh-CN.md#队列统计)。启动前被跳过的步骤不会写入状态文件。 |
| Bray–Curtis 距离为 `NA` | 检查 `diversity_status.json` 中总覆盖度为零的样本列表。涉及这些样本的距离没有定义。 |

**参考手册** · [输出文件](../reference/outputs.zh-CN.md) · [共识参数](../reference/parameters.zh-CN.md#候选判定)
