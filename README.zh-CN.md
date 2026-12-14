# AutoPlasm (Nextflow)

## 1. 仓库内容介绍

AutoPlasm 是面向宏基因组数据的质粒分析流程，基于 Nextflow DSL2 构建，以
`nextflow run` 为统一入口。流程从测序读段或已有组装出发，完成候选质粒识别、
结构证据分析、分型、功能注释和序列比较，并按需开展质粒分箱、宿主关联及
跨样本丰度分析，最终生成汇总表和分析报告。

仓库采用模块化设计：主流程按输入平台选择子流程，各分析工具封装为独立模块，
通过参数组合启用。已有 nf-core 实现的工具使用仓库内固定版本的模块；质粒专用
工具及统计、报告功能由自研模块和脚本衔接。Nextflow 负责依赖调度、任务缓存和
断点续跑，软件环境与数据库路径通过配置传入。

| 路径 | 作用 |
|---|---|
| [main.nf](main.nf) | 流程入口、参数校验、样本表读取及平台路由 |
| [nextflow.config](nextflow.config)、`conf/` | 默认参数、执行环境、资源和工具配置 |
| `subworkflows/` | 各平台流程与检测、注释、定量等分析子流程 |
| `modules/nf-core/`、`modules/` | 固定版本的 nf-core 模块与自研工具模块 |
| `lib/`、`bin/` | 输入和资源处理、结果整合、统计及报告脚本 |
| `envs/`、`containers/` | 软件环境定义与部分容器构建文件 |
| `assets/` | 样本表格式说明、示例及报告模板 |
| `docs/`、`tests/` | 设计和工具接口文档、回归测试与验证材料 |

支持五种输入模式，一次运行通过 `--platform` 选择一种：

| 模式 | 输入与分析路线 |
|---|---|
| `illumina` | 双端短读段，经 fastp 质控后使用 MEGAHIT（默认）或 metaSPAdes 组装 |
| `ont` | ONT FASTQ、BAM 或 POD5，经长读段质控后使用 metaFlye 组装，可选 medaka 抛光 |
| `pacbio_hifi` | HiFi FASTQ 或 BAM，经 HiFiAdapterFilt 处理后使用 hifiasm-meta 组装 |
| `hybrid` | 双端短读段与 ONT 长读段，使用 OPERA-MS（默认）或 hybridSPAdes 混合组装 |
| `assembly` | 已有组装 FASTA，直接进入组装评估及质粒分析 |

组装后的核心分析包括 geNomad 质粒识别、共识整合与结构证据分析，默认开展
PlasmidFinder/MOB-typer 分型、Bakta/AMRFinderPlus/ISEScan/IntegronFinder
注释及 MMseqs2 序列比较。PLASMe、PlasX、Platon、质粒分箱、MAG、宿主关联、
DESeq2 和 FastSpar 网络分析等能力可按需开启。

有读段的模式还提供丰度定量：跨样本分析使用全部样本组装序列构建共享参考，
去除完全相同及反向互补相同的序列后重新比对，形成统一特征矩阵。
`hybrid` 的跨样本定量只使用短读段；`assembly` 跳过读段质控、覆盖度、丰度、
MAG、宿主关联和跨样本丰度统计。

默认启用 geNomad、PLASMe、PlasX 和 Platon 进行三层质粒识别。分层标签、环状候选和宿主关联均属于候选
证据；共享定量代表序列特征丰度，MMseqs2 比较目录独立于定量参考。

## 2. 分析流程使用方法

### 2.1 准备运行环境与数据库

在仓库根目录执行下文命令。准备 Nextflow 及兼容 Java 环境；仓库已有验证记录
使用 Nextflow 26.10.0 和 Java 21。推荐先使用 `-profile conda` 或
`-profile mamba`，并安装对应的 Conda/Mamba。模块环境由
`modules/nf-core/` 和 `envs/` 中的环境文件定义。

也可选择 `docker`、`podman` 或 `singularity` profile；运行前需准备所选模块
要求的镜像，自研模块的镜像不一定可从公共仓库直接拉取。ONT POD5 输入需要将
Dorado 安装到 `PATH`；默认混合组装器 OPERA-MS 也需手动安装，或改用
`--hybrid_assembler hybridspades`。

数据库需预先准备，流程不自动下载。默认读段分析需要以下数据库路径：

| 参数 | 用途 |
|---|---|
| `--genomad_db` | geNomad 数据库，所有平台必需 |
| `--bakta_db` | Bakta 注释数据库 |
| `--amrfinderplus_db` | AMRFinderPlus 数据库，指向已准备的版本目录，如 `latest/` |
| `--mob_suite_db` | MOB-typer 数据库 |
| `--metaphlan_db` | MetaPhlAn 群落分析数据库，`assembly` 模式默认跳过此分析 |

启用可选工具时，还需传入对应的数据库、模型或源码路径，例如 Platon 的
`--platon_db`、RGI 的 `--card_db`、CheckM2 的 `--checkm2_db` 和
GTDB-Tk 的 `--gtdbtk_db`。完整参数见 [nextflow.config](nextflow.config)，
特殊工具的资源要求见 [工具接口文档](docs/tool-audit/contracts/)。

### 2.2 编写样本表

样本表必须为 TSV 文件，首行为表头，各列使用实际制表符分隔。推荐使用输入文件
的绝对路径。`sample_id` 必须全表唯一，且符合
`[A-Za-z0-9][A-Za-z0-9_.-]*`；`group` 用于跨样本分组分析。

在仓库根目录可用以下命令生成一个双端短读段样本表示例；运行前替换其中的路径：

```bash
printf 'sample_id\tgroup\tread1\tread2\nS1\tcase\t/data/S1_R1.fastq.gz\t/data/S1_R2.fastq.gz\nS2\tcontrol\t/data/S2_R1.fastq.gz\t/data/S2_R2.fastq.gz\n' > samples.tsv
```

各平台需要的输入列如下：

| `--platform` | 样本表输入列 |
|---|---|
| `illumina` | `read1`、`read2` |
| `ont` | `long_reads`、`bam`、`pod5` 三者选一 |
| `pacbio_hifi` | `long_reads` 或 `bam` |
| `hybrid` | `read1`、`read2`，以及 `long_reads`、`bam`、`pod5` 中的一种长读段输入 |
| `assembly` | `assembly` |

ONT/hybrid 同时填写多种长读输入时，按 `pod5 → bam → long_reads` 的优先级选择。
样本表中的 `platform` 列仅作记录，实际模式由命令行 `--platform` 决定。
如需去除宿主序列，填写每个样本的 `host_reference` 列，或使用全局
`--host_reference /data/host.fasta`；样本表设置优先。
完整列说明见 [样本表格式](assets/samplesheet_schema.md)。

### 2.3 启动分析与断点续跑

默认 Illumina 分析示例：

```bash
nextflow run . \
    -profile conda \
    --platform illumina \
    --samplesheet samples.tsv \
    --outdir results/run1 \
    --genomad_db /db/genomad \
    --bakta_db /db/bakta \
    --amrfinderplus_db /db/amrfinderplus/latest \
    --mob_suite_db /db/mob_suite \
    --metaphlan_db /db/metaphlan
```

使用已有组装时，准备包含 `sample_id` 和 `assembly` 列的 `assemblies.tsv`，运行：

```bash
nextflow run . \
    -profile conda \
    --platform assembly \
    --samplesheet assemblies.tsv \
    --outdir results/assembly_run \
    --genomad_db /db/genomad \
    --bakta_db /db/bakta \
    --amrfinderplus_db /db/amrfinderplus/latest \
    --mob_suite_db /db/mob_suite
```

ONT、HiFi 和 hybrid 分析使用相同的启动方式，替换 `--platform`、样本表及输出
目录，并准备对应输入和软件。当前 hybrid 长读路径按 ONT 处理。

中断后在原命令末尾添加 `-resume` 可复用符合缓存条件的任务；保留仓库运行目录
中的 `.nextflow/` 和 `work/`。建议每次独立分析使用新的 `--outdir`，便于区分结果。

### 2.4 按需调整分析参数

命令行列表参数使用逗号分隔，例如
`--plasmid_detection_tools 'genomad,platon' --platon_db /db/platon`。
工具列表使用空字符串（如 `--plasmid_binning_tools ''`）表示关闭该列表；
geNomad 为必选工具。

| 目的 | 参数与默认行为 |
|---|---|
| 更换组装器 | `--short_read_assembler metaspades`；混合模式可用 `--hybrid_assembler hybridspades` |
| 选择质粒检测工具 | `--plasmid_detection_tools 'genomad,platon'`；可指定工具子集，默认四个工具均需准备对应资源 |
| 选择共识策略 | `--consensus_method tiered`（默认），另支持 `single_tool`、`intersection`、`majority_vote`、`weighted_vote` |
| 调整 C 层阈值 | `--tier_c_short 0.975 --tier_c_long 0.997`，取值范围 [0, 1]，包含等号 |
| 启用质粒分箱 | `--plasmid_binning_tools`，可选 `plasmaag`、`gplas2`、`mob_recon`、`recycler`，默认关闭 |
| 启用 MAG 分析 | 如 `--mag_tools 'metabat2,checkm2,gtdbtk'`，需配套数据库；多分箱器组合须显式加入 `das_tool` |
| 启用宿主关联 | `--host_plasmid_linking true`，默认方法为 `co_abundance`，需要读段定量结果 |
| 开启 FastQC | `--run_fastqc true`；MultiQC 默认开启，HiFi 路径当前未接入 |
| 跨样本统计 | 候选质粒 contig 多样性默认开启，内部差异分析默认关闭；`--min_diversity_samples 3`、`--min_group_replicates 3` |
| 启用 DESeq2 | `--run_differential_deseq2 true`，使用质粒整数计数表和 `~ group` 模型 |
| 启用网络分析 | `--run_network true`，默认 `--network_min_samples 20`；过滤后还需满足特征数等条件 |

`gplas2` 和 `recycler` 要求同次 metaSPAdes 或 hybridSPAdes 组装生成的图；
PlasMAAG 当前限 Illumina 模式，并需提供 `--plasmaag_source`。
CRISPR 宿主关联尚未实现；`sequence` 方法目前只保留 TETRA 探索性分数，
不产生宿主链接。可选工具的部署与输入要求应在启用前核对。

### 2.5 查看分析结果

结果发布到 `--outdir`，默认目录为 `results/plasmid_analysis`。
以下目录按实际启用的分支和输入生成：

| 结果目录 | 内容 |
|---|---|
| `00_input_validation/`、`01_qc/` | 输入转换、质控及宿主去除结果 |
| `02_assembly/`、`03_assembly_qc/` | 组装、覆盖度、组装质量评估及可选抛光结果 |
| `04_plasmid_detection/` | 质粒预测、共识结果及结构证据 |
| `05_plasmid_binning/`、`06_plasmid_typing/` | 可选分箱与质粒分型结果 |
| `07_host_prediction/` | 群落分析、可选 MAG 和宿主关联结果 |
| `08_annotation/`、`09_comparative_genomics/` | 功能注释及序列比较结果 |
| `10_abundance/`、`tables/` | 本地与共享参考定量、合并丰度表及样本状态 |
| `11_diversity/`、`12_network/` | 满足条件的多样性、差异分析和可选网络结果 |
| `report/` | 分析汇总报告、方法说明及报告输入清单 |
| `pipeline_info/` | Nextflow 执行报告 `report.html` 与时间线 `timeline.html` |

优先查看 `report/` 中的分析报告，再结合各工具原始结果、状态表及
`pipeline_info/` 的执行记录检查本次分析。未生成某类结果可能由功能未启用、
无候选输入或样本数不足引起，应结合相应状态记录判断。


### 质粒候选分层与统计范围

默认使用 **tiered**。四工具模式将每条输入 contig 的判断写入共识表，**candidate_tier** 标明互斥分层。三个入选层均进入候选 FASTA，报告按样本分别统计。

| 层级 | 判定条件 |
|---|---|
| A | 至少三个工具报阳性 |
| B | 恰好两个工具报阳性且包括 PLASMe |
| C | 仅 PLASMe 报阳性，证据为 Transformer，原始分数在长度小于 1,000 bp 时 ≥0.975，在长度 ≥1,000 bp 时 ≥0.997 |
| not_selected | 其余片段 |

阈值来自 gut_v3 模拟数据的内部调参。共识表保留 `plasme_evidence`、`plasme_source_score` 与 `tier_c_threshold`。缺失、非有限、越界分数和 BLASTn 单票无法进入 C 层。A、B 层只看阳性票。最终结果以 `plasmid_call` 为准，分层模式的 `combined_prediction` 与之相同，其他模式保留旧的严格多数对照列。

使用 `--consensus_method majority_vote` 恢复原规则。显式配置两个或三个检测工具时，分层模式使用该子集的严格多数。仅启用 geNomad 时使用 `single_tool`。已配置但结果缺失的工具仍记为 unknown，不缩小配置集合。实际方法见 `consensus_method`，请求的方法见 `requested_method`。

Diversity and optional internal differential analysis now consume only the shared
candidate-plasmid contig subset, with an explicit `plasmid_id` input contract.
Outputs are under `11_diversity/candidate_plasmid_contigs/`; full-contig tables remain
available in `tables/`, but are not silently used for these analyses. Feature units
are exact-sequence contigs, not complete plasmids or families. `input_table_md5` is the
input measurement-table checksum (not a sequence-catalogue hash). Bray-Curtis uses
TSS coverage proportions; distances involving zero-total samples are NA.
Internal Welch tests are disabled by default and remain exploratory when enabled:
switching the feature table does not correct confounding or repeated measurements.
