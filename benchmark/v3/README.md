# AutoPlasm V3 肠道宏基因组重建包

本包只有配置、脚本及历史参考，不包含 V3 FASTQ。以下命令以解压后的 gut_v3 文件夹为根目录。仅在 icloudmmc 的 SGE 计算节点下载和模拟。

## 云端入口

先在本机解压归档并上传到个人目录下的新目录。不要覆盖已经存在的运行目录。集群登录节点仅查看负载、空间并投递任务。

```bash
unzip gut_v3.zip
ssh -p 20020 guobingkang@172.18.5.221 'hostname; command -v qsub; qhost | head -20; df -h /data3'
rsync -a -e 'ssh -p 20020' gut_v3/ guobingkang@172.18.5.221:/data3/Group7/guobingkang/autoplasm-gut-v3/
ssh -p 20020 guobingkang@172.18.5.221
cd /data3/Group7/guobingkang/autoplasm-gut-v3
export V3_PYTHON=/data3/Group7/guobingkang/conda/bin/python
bash benchmark/v3/submit.sh
qstat -u guobingkang
```

预计准备约 25 GiB 工作空间，请结合组配额与在跑任务核对。使用 Python ≥3.10 和 NumPy ≥1.20。需计算节点能访问 NCBI FTP 的 HTTPS 端点及 E-utilities。默认解释器和节点外网未实测。每任务 1 slot、8 GiB，样本作业同时最多两个。下载单流。提交日志见 jobs.tsv 和 logs/。先核对 panel.json、READY，再核对每个样本的 QC_PASS 和 SHA256SUMS。无 READY 时不生成 reads。

## 面板

- benchmark/v3/strains.tsv 含原始 12 个 RefSeq 组装和 108 个 GenBank 候选，合计 103 个去重二名法名称。未给出 strain 字段的两行保留空值，以 assembly_name 和版本化 accession 定位。名称依据组装报告或项目表，未做同义名归并。
- 新增名单来自 [NCBI PRJEB124963](https://www.ncbi.nlm.nih.gov/bioproject/1523597)。筛选时优先不同物种与不重复 BioSample，再补多序列组装。此设计偏向多复制子组装，不能估计人群中的自然质粒携带率。project_sequences 是项目表 Chrs 列，仅用于候选排序。严禁按该数减一标记质粒。
- 按清单顺序检查组装版本、BioSample、NCBI MD5 和每条序列的类型与长度，按染色体摘要去重。未明确归属的组装跳过。原始 12 株必须保留。需要补充时按 reserve.tsv 顺序从 46 个候补中递补，最终 120–166 个组装、至少 80 个物种名、至少 200 条不同序列摘要的质粒、最多 400 条质粒记录。未达标停止。摘要按原始序列方向和起点计算，不能代表独立质粒家族。下载、校验或版本错误会中止，不会无提示换源。
- seed/original/ 保留原始下载、组装报告、标准化参考和 URL。seed/GUT01 至 GUT06 保留历史组成及运行清单，不含旧 FASTQ。seed/SHA256SUMS 校验 59 个存档文件。新下载和报告在 raw/，对应路径及序列映射见 panel.json，来源校验见 sources.sha256。复现实验请保留整个运行目录，包括环境版本和代码。原始命名和历史路径以旧清单为准，不依赖那些绝对路径读取序列。

## 读段参数

- params.json 设定 GUT07–11 种子 20261221–20261225。每组 16,666,667 对，PE150，5,000,000,100 bp。片段正态分布 270±27 bp，读段质量 Q35 至 Q24，按质量值产生替换错误。共享同一参考面板，按 seed+100 抽取对数正态权重，sigma 1.35，宿主内部按复制子长度分配，未单独拟合质粒拷贝数。
- 随机背景 0.5%，人线粒体 NC_012920.1 占 0.01%，crAssphage JQ995537.1 占 0.1%，酵母 I 号染色体 NC_001133.9 占 0.05%。这些是压力测试设定。生物背景只代表对应参考片段。非随机读对中按批次约 2% 重复模板，不额外增加读对。背景和随机行均不计入菌株与质粒。使用 composition.tsv 的 niche 字段区分。读对按来源连续写入，请勿直接截取文件头部抽样。
- 每组 reads/R1.fastq.gz、reads/R2.fastq.gz、composition.tsv、read_counts.tsv、manifest.json。无组装或投票分析。QC_PASS 表示双端 ID、读长、质量长度和总量通过。背景来源不得默认标为细菌染色体。

## Benchmark（2026-12-14）

5 个样本（GUT07–11）已在 icloudmmc 完成模拟、组装、真值标注、四工具检测、共识回放和汇总。归档位于 `results/gut_v3/`：

- `gut_v3_results_2026-12-14.tar.gz`（465 MB，447 文件）：面板与参数、每样本 contigs/truth、四工具归一化输出、9 个 arm 的 consensus/eval、`pooled_metrics.tsv`、`comparison.tsv`、`report.md` 和运行日志。
- `gut_v3_reads_2026-12-14.tar`（9.2 GB）：5 个样本的 gzip FASTQ。
- 两个同名 `.sha256`。

contig 二分类、5 样本汇总的主要指标：

| arm | precision | recall | F1 |
|---|---:|---:|---:|
| single-plasme | 0.489 | 0.462 | 0.475 |
| single-platon | 0.460 | 0.109 | 0.176 |
| single-plasx | 0.346 | 0.080 | 0.130 |
| single-genomad | 0.153 | 0.083 | 0.108 |
| ALL-weighted-equal | 0.669 | 0.159 | 0.256 |
| ALL-majority | 0.915 | 0.069 | 0.128 |
| ALL-intersection | 0.971 | 0.022 | 0.043 |
| G+X | 0.687 | 0.035 | 0.067 |

召回的瓶颈在 <1 kb 质粒 contig；3–10 kb 层严格多数 recall 约 0.36。两处协议行为需在引用时注明：`ALL-weighted-legacy`（权重 0.6/0.15/0.15/0.1、阈值 0.5）与单 geNomad 完全一致，因为只有 geNomad 单工具可达阈值；冻结共识把工具未输出的 contig 记为 `unknown`（不是阴性），严格多数在阳性-only 工具上因此偏低。运行方法见 `bench/README.md`。
