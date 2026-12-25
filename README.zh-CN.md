# PlasmidSolver

[使用文档](docs/README.zh-CN.md) · [安装与配置](docs/getting-started/installation.zh-CN.md) · [Docker 构建与 CI/CD](containers/README.zh-CN.md) · [快速入门](docs/getting-started/quickstart.zh-CN.md) · [参数](docs/reference/parameters.zh-CN.md) · [输出](docs/reference/outputs.zh-CN.md) · [English](README.md)

PlasmidSolver 是基于 Nextflow DSL2 的宏基因组质粒分析流程。它从测序读段或已有组装中
识别候选质粒片段（contig），并进行分型、注释和序列比较。每个样本都会得到候选序列的
FASTA 文件和逐条记录判定依据的共识表。提供读段时，流程还会在同一套参考序列上计算跨样本丰度。

## 快速开始

想先预览图表，可以用[模拟数据绘制五张统计图](docs/guides/figures.zh-CN.md#试用模拟数据)。
这个示例只需要 Python 绘图环境，无需准备测序数据。

在仓库根目录运行以下命令，检查 Nextflow 能否读取项目配置。这一步只需要 Java 和
Nextflow，无需准备样本或数据库。

```bash
nextflow config -profile conda -flat .
```

以 Illumina 双端读段为例，先按照[安装指南](docs/getting-started/installation.zh-CN.md)
准备软件并将资源路径写入 `resources.config`，再按照[快速入门](docs/getting-started/quickstart.zh-CN.md)
准备制表符分隔的样本表 `samples.tsv`。使用 Conda 启动流程。

```bash
nextflow run . -profile conda -c resources.config \
    --platform illumina --samplesheet samples.tsv --outdir results/run1
```

运行结束后，打开 **`results/run1/report/report.html`** 查看分析摘要和默认嵌入的统计图。
点击 **All figures and downloads** 进入 `report/figures/index.html`，可下载 PDF、SVG 和 600 dpi PNG 文件。
[绘图指南](docs/guides/figures.zh-CN.md)介绍如何重绘单图，
[结果解读指南](docs/guides/interpretation.zh-CN.md)介绍如何从候选数追溯到每条 contig 的判定依据。

## 支持的输入

每次运行用 `--platform` 选择一种模式。各模式适用的分析见[工作流指南](docs/guides/workflow.zh-CN.md)。

| 模式 | 输入 | 默认组装方式 |
| --- | --- | --- |
| `illumina` | 双端 FASTQ | MEGAHIT |
| `ont` | Oxford Nanopore FASTQ、BAM 或 POD5 | metaFlye |
| `pacbio_hifi` | PacBio HiFi FASTQ 或 BAM | hifiasm-meta |
| `hybrid` | Illumina 双端读段和 Oxford Nanopore 长读段 | OPERA-MS |
| `assembly` | 已组装的 FASTA | 直接使用输入的 contig |

## 如何理解结果

- **单个样本**默认综合 geNomad、PLASMe、PlasX 和 Platon 的结果。
  [三个候选层级](docs/guides/interpretation.zh-CN.md#候选分层)记录各工具提供的证据。一条 contig 可能只覆盖质粒的一部分。
- **[质粒分箱](docs/guides/workflow.zh-CN.md#可选的质粒分箱)**默认关闭。MOB-recon、gplas2 和 Recycler 分别输出结果。
  PlasMAAG 已停用，升级时请从旧配置的 [`plasmid_binning_tools`](docs/reference/parameters.zh-CN.md#其他分析) 中移除 `plasmaag`。
- **跨样本分析**使用读段在共享参考上度量不同序列的丰度。
  [共享丰度表](docs/reference/outputs.zh-CN.md#共享丰度)使用队列统一的特征 ID，和单个样本报告中的 contig ID 有区别。

多次运行后，请按[批次核对指南](docs/guides/batches.zh-CN.md)检查样本分组和报告计数。

## 参与开发

[项目计划与看板](docs/development/project.zh-CN.md) · [代码存放与命名](docs/development/repository.zh-CN.md) · [贡献与评审](CONTRIBUTING.zh-CN.md) · [变更记录与升级说明](CHANGELOG.zh-CN.md)

[模拟图册](examples/statistical_figures/README.md)提供更多绘图示例，便于检查图稿效果。
[开发指南](docs/development/README.zh-CN.md)介绍代码结构、软件版本来源和测试。
命令行接口由[流程入口](main.nf)和[默认配置](nextflow.config)定义。
