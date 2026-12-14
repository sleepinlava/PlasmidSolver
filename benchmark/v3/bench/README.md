# V3 benchmark 运行说明

本目录是基于 `../source.py` 与 `../sample.py` 锁定面板和读段后的下游 benchmark。
四个检测工具彼此独立，按“工具 × 样本”拆成 SGE 数组作业并行；工具内部仍使用冻结的
生产包装脚本（`/data3/Group7/guobingkang/autoplasm-benchmark/targeted_*.py`）。

## 阶段

| 脚本 | 作业 | 资源 | 说明 |
|---|---|---|---|
| `assemble.sh` | `v3asm` | 8 slot / `vf=8G` / `tc=2` | MEGAHIT 1.2.9，`--memory 60GB`，`--min-contig-len 200` |
| `truth.sh` | `v3truth` | 8 slot / `vf=4G` / `tc=2` | `label_truth.py`，megablast 对锁定面板 + 背景参考 |
| `tool.sh <tool>` | `v3_genomad` 等 | 8 slot / `vf=8G` / `tc=2` | 每工具一个数组，`-t 1-5`；已成功的 receipt 自动跳过 |
| `replay.sh <sample>` | `v3replay_<sample>` | 1 slot / `vf=2G` | 每样本一个作业；生产 `plasmid_consensus.R` 回放 9 个 voting arm，并 `evaluate.py` 打分 |
| `pool.sh` | `v3pool` | 1 slot / `vf=2G` | `-hold_jid` 所有 replay 作业；生成 `pooled_metrics.tsv`、`comparison.tsv`、`report.md` |
| `archive.sh` | 手动 qsub | 1 slot / `vf=2G` | 结果 tar.gz + reads tar（FASTQ 已 gzip，store 不重压） |

`submit_bench.sh` 负责整链提交：assemble → truth → 四个工具数组（`-hold_jid truth`）
→ replay → pool。数组 ID 解析兼容 `qsub -terse` 返回的 `<id>.<tasks>:1`。
replay 按样本拆开，某样本的四工具一完成即可打分，不必等最慢样本；pool 用
`-hold_jid <replay ids>` 汇总。`replay.sh` 接受显式样本参数，便于单样本预检和断点重跑。

## 真值与评分

- 参考序列为 `panel.json` 中的 120 个组装（chromosome/plasmid）+ 3 个背景
  （human mtDNA、crAssphage、酵母 chrI）。contig 按最佳 BLAST 命中分类；
  与最佳分 99% 内的命中跨类时记 `ambiguous`，无命中记 `unknown`。
- `evaluate.py` 只对 `plasmid`/`chromosome`/`virus` 真值计算 TP/FP/FN/TN，
  `ambiguous` 与 `unknown` 不计入二分类指标；crAssphage 的 `virus_FPR` 单独报告。
- arm：单工具、`G`（geNomad）、`G+X`、严格多数、交集、两套加权、三个 LOO。

## 与生产流程的差异（必须随结果一起引用）

1. `source.py` 会丢弃短于 150 bp 或含非 IUPAC 字符的单个复制子，保留组装，
   并在 `panel.json` 的 `dropped_records` 记录。V3 片段均值 270 bp，短复制子无法模拟。
2. 真值使用 `blastn -task megablast -subject`：读段来自锁定面板的精确复制子，
   且 `-db` 在该 NFS 上触发 `Database memory map file error`。这与 V2 的
   `-task blastn` 不同，比较跨版本指标时需注意。
3. 检测阶段按工具并行，而非单样本顺序执行；单工具输出与生产包装脚本一致。
4. 无宿主去除、无组装后处理；benchmark 从 `reads/` 直接组装。

## 产物

```
GUT07..GUT11/
  bench/assembly.json         contig 数、总长、sha256
  bench/contigs.fa            MEGAHIT final contigs
  bench/truth.tsv             contig 真值
  bench/detect/<tool>/        receipt.json、aligned.tsv、metrics.tsv/json
  bench/replay/<arm>/         consensus.tsv、predictions.tsv、receipt.json
  bench/eval/<arm>/           aligned.tsv、metrics.tsv
bench/
  pooled_metrics.tsv          按 arm/长度分层/加权汇总
  comparison.tsv              单工具与共识 arm 对比
  sample_summary.tsv          每样本读段、组装、真值统计
  report.md                   汇总报告
```
