# 分级测试集合

在仓库根目录运行。上游固定版本、许可和适配说明见 [UPSTREAM.md](UPSTREAM.md)。

测试环境变量统一使用 `PLASMIDSOLVER_` 前缀。沿用旧变量的 Bash 环境可在导出变量后
加载 [env.sh](env.sh)，已设置的新变量优先。直接运行测试时使用新名称，详见[迁移说明](../../CHANGELOG.zh-CN.md#项目更名)。

| 级别 | 测试目标 | 判定 |
| --- | --- | --- |
| P0 | [输入校验用例](validation.nf.test)覆盖样本表错误、缺失的必需资源、非法平台或组装器、已停用或不兼容的选项等 | 必须明确失败，并且没有成功执行分析任务 |
| P1 | 现有 nf-core fastp、fastqc、samtools/sort、megahit 完整测试 | 保留上游断言及快照；分别统计真实运行与 stub |
| P2 | Illumina、assembly、ONT、hybrid、HiFi 核心流程 | 真实工具运行成功，trace 无失败；共识、结构、组装评估、丰度和报告符合契约 |
| P3 | 单节点真实小数据（`nodes-*.nf.test`，详见 [COVERAGE.md](COVERAGE.md)） | process/workflow 成功 + 输出契约断言；断言用上游固定事实 |
| P4 | 适用的真实 shotgun 多样本与非空质粒统计链路（待验收） | 实际拟合、网络资格与报告 |

P0/P2 使用 `P0`/`P2` tag，P2 还可按平台 tag 筛选。P1 直接选择已有文件，
没有为了添加 tag 修改上游测试。缺失程序、数据库或网络导致的失败必须报告为环境阻塞，
不能改成 skip、更新快照或用 stub 的成功替代。`--dry-run` 只说明用例可被发现。

## uv 隔离环境

```bash
export UV_CACHE_DIR=/tmp/plasmidsolver-uv-cache
uv sync --project tests/nf-test --locked
# P2 的 Python 工具；含 geNomad 的 TensorFlow 依赖，首次下载较大。
uv sync --project tests/nf-test --locked --extra pipeline
```

Python 固定为 3.12，环境位于本目录 `.venv/`；不要使用 `--active`，以免使用外部环境。
`uv.lock` 锁定完整依赖解析。`--no-sync` 的执行命令保留已经安装的可选依赖。

## 固定的上游测试前置模块

[前置模块](prerequisites/)与生产模块分开维护。更新依赖时同时核对上游版本、来源记录和许可。
各级用例的执行、环境阻塞和未验证范围按版本分别记录。发布包中仅保留可公开的测试材料。
