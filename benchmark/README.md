# GUT04–06 肠道模拟压力测试

使用 Python 和 NumPy（本次为 2.5.4）。从仓库根目录运行，输出路径须为新目录。

```bash
python benchmark/gut_v2.py --out results/gut_v2_repeat
python benchmark/check_gut_v2.py results/gut_v2_repeat
```

默认输入为本地 meta_gut/benchmark/autoplasm_majority_benchmark_bundle/benchmark/data/gut_genomes。
也可用 `--panel` 指向同结构的目录。验证器针对默认 12 株、48 条质粒的源面板。
原始 GUT01–03 保留，主流程和投票规则不变。

## 实验设计

- 12 个天然参考各保留一份，增加两份近缘模拟序列。simA 在染色体和原有质粒上分别随机替换约 0.3% 的碱基，simB 只保留染色体并替换约 1.2%。这些是计算模拟参数，未用临床数据拟合。96 条质粒来自 48 条亲本，不能作为 96 个独立天然样本。按亲本分组可避免同一亲本的变体跨训练集和测试集。
- 三组共享参考，种子记录在各自的 manifest.json。按对数正态权重分配读对（--sigma 1.35），每株内部按复制子长度分配，未模拟质粒拷贝数差异。每组默认 3,703,704 对，双端 150 bp，片段长度均值 270 bp，标准差 27 bp。
- --background 0.01 为随机碱基读对，占总预算的 1%。--duplicate 0.02 在生物来源读对中按批次复制模板后独立加错。两端采用相同的 Q35 至 Q24 质量曲线。随机背景不代表宿主、病毒或食物 DNA，不能计为额外菌株或染色体。按来源连续写入，请勿截取文件头部做子抽样。
- 近缘菌株对组装的影响可参考 [CAMI II, Nature Methods 2022](https://doi.org/10.1038/s41592-022-01431-4)。本组使用独立模拟器，和原 CAMISIM 组的结果不能单独归因于群落复杂度。需要定量归因时应在同一模拟器内设置匹配对照。

## 文件

每个样本的 reads/R1.fastq.gz 和 reads/R2.fastq.gz 为配对输入。composition.tsv 的 random_background 行单独计数。read_counts.tsv 记录各复制子的读对数、重复模板及错误数。genomes/ 为共享参考，replicons.tsv 记录亲本、替换数和序列摘要。qc.tsv 由验证器生成。这里的覆盖表示来源读对数大于零，不能推断完整组装或正确识别。

这些是 reads 阶段的输出。尚未产生组装 contig、contig 真值和投票指标。旧版 CAMISIM build 命令会重新生成 reads，不适用于本目录。
