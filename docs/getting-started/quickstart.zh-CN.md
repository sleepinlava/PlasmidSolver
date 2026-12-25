# 第一次运行

[文档首页](../README.zh-CN.md) / 入门 · [English](quickstart.md)

先完成[软件与资源配置](installation.zh-CN.md)，再从下面两个示例中**选择一个**，在仓库根目录操作。
示例使用实际制表符创建样本表。若已有同名文件，请换用新文件名。启动 Nextflow 前，
请将示例路径替换为自己的文件路径。

## Illumina 双端读段

创建 `samples.tsv`，每个样本占一行，两个读段文件各占一列。

```bash
printf 'sample_id\tread1\tread2\nS1\t/data/S1_R1.fastq.gz\t/data/S1_R2.fastq.gz\n' > samples.tsv
```

选用 Conda 环境，加载安装步骤中准备的资源配置文件。

```bash
nextflow run . -profile conda -c resources.config \
    --platform illumina --samplesheet samples.tsv --outdir results/run1
```

运行结束后，打开 `results/run1/report/report.html`，在样本汇总表里找到 `S1`，
对照[共识表](../guides/interpretation.zh-CN.md)核对 `consensus_plasmids` 列的候选数。
默认配置下，打开 `results/run1/report/figures/index.html` 即可[下载图稿](../guides/figures.zh-CN.md)。
本例只有一个样本，未达到多样性分析默认要求的三个样本。

## 已有组装

如果每个样本已有 FASTA 文件，把路径填入 `assembly` 列，运行时选择 `assembly` 模式。
默认资源文件可以省略 `metaphlan_db`。

```bash
printf 'sample_id\tassembly\nS1\t/data/S1.fasta\n' > assemblies.tsv
```

```bash
nextflow run . -profile conda -c resources.config \
    --platform assembly --samplesheet assemblies.tsv --outdir results/assembly_run
```

打开 `results/assembly_run/report/report.html` 查看结果。流程会评估提供的组装，
跳过依赖读段的测量。默认仍会显示样本计数图，共享丰度表和对应图表则不会生成。

## 样本表列

样本表必须是带表头的 TSV 文件。`sample_id` 在表内唯一，且符合
`[A-Za-z0-9][A-Za-z0-9_.-]*`。建议使用绝对路径，未用的单元格留空。
所有行都要符合本次运行的 `--platform`。可选的 `platform` 列仅用于记录。

| `--platform` | 除 `sample_id` 外还需要的列 |
| --- | --- |
| `illumina` | `read1` 和 `read2` |
| `ont` | `pod5`、`bam`、`long_reads` 三选一 |
| `pacbio_hifi` | `bam`、`long_reads` 二选一 |
| `hybrid` | `read1` 和 `read2`，另从 `pod5`、`bam`、`long_reads` 中选一列提供 ONT 数据 |
| `assembly` | `assembly` |

- **长读段**按表中列出的顺序取第一个非空值。`pod5` 填写目录路径，`long_reads` 填写 FASTQ 路径。
- **分组**信息填写在 `group` 列中，供组间比较使用。每个样本单独占一行。
- **宿主参考**可以逐样本指定。`host_reference` 列非空时，优先使用该值，否则使用全局 `--host_reference`。

[示例样本表](../../assets/samplesheet_example.tsv)把多种平台放在一起展示[各列的用法](../../assets/samplesheet_schema.md)。
实际运行时只复制与所选平台相符的行，并保留表头。

## 断点续跑

保留启动目录的 `.nextflow/` 缓存和任务工作目录（默认为 `work/`）。
在原命令末尾追加 `-resume`，Nextflow 会[复用满足条件的任务](https://docs.seqera.io/nextflow/cache-and-resume)。
每次独立分析建议使用新的 `--outdir`。

**下一步** · [解读结果](../guides/interpretation.zh-CN.md) · [查看参数默认值](../reference/parameters.zh-CN.md)
