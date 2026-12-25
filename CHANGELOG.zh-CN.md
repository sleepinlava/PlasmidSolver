# PlasmidSolver 变更记录

[项目首页](README.zh-CN.md) · [项目看板](docs/development/project.zh-CN.md) · [English](CHANGELOG.md)

## 1.0.0 · 2026-12-25

首次从独立源码树发布。验证范围见[发布清单](docs/development/project.zh-CN.md)。

### 项目更名

AutoPlasm 统一更名为 **PlasmidSolver**。Nextflow 的 `manifest.name` 从
`autoplasm-nextflow` 改为 `PlasmidSolver`。主流程入口、主流程参数、用户设置的
`project_name`、输出文件名和表格列名不变。报告标题使用新名称。

| 现有用法 | 迁移方式 |
| --- | --- |
| 本地 Docker 任务镜像 | 四个本地标签前缀由 `autoplasm-` 改为 `plasmidsolver-`。更新启动镜像，为版本匹配的任务镜像添加[新标签](containers/README.zh-CN.md#本地镜像迁移)或重新构建。GHCR 路径不变 |
| 项目 Conda 环境 | 新建环境使用 `plasmidsolver-*`。已有环境不会自动更名。手动按名称激活时核对实际环境名 |
| 测试环境变量 | 把 `AUTOPLASM_*` 改为 `PLASMIDSOLVER_*`。旧环境可先在 Bash 中加载 [tests/nf-test/env.sh](tests/nf-test/env.sh)，再启动测试。Nextflow 测试配置仍接受旧的 `AUTOPLASM_TEST_DATA`，新值优先 |
| 仓库内的固定路径 | `modules/binning/recycler_align.yml` 移至 [envs/recycler_align.yml](envs/recycler_align.yml)，`envs/plasx-anvio.yml` 更名为 [envs/plasx_anvio.yml](envs/plasx_anvio.yml)。 |

### 公开包与内部配置

- 公开入口为 `main.nf`。`bin/` 仅包含流程脚本及其运行时依赖。
- 独立批次汇总、离线校准、运维监控和历史审计工具保留在内部。核对已有报告时参见[批次说明](docs/guides/batches.zh-CN.md)。
- 基准工作区、私有测试材料和执行记录不随版本分发。分享前运行[隐私检查](docs/development/repository.zh-CN.md#公开范围检查)。

### 升级前检查

停用 PlasMAAG 会影响旧配置和读取历史汇总的脚本。

| 受影响的用户 | 升级时需要处理的事项 |
| --- | --- |
| 旧配置仍选用 PlasMAAG | 从 [`plasmid_binning_tools`](docs/reference/parameters.zh-CN.md#其他分析) 中移除 `plasmaag`，否则流程会在提交任务前退出 |
| 脚本依赖旧批次汇总 | [核对历史批次](docs/guides/batches.zh-CN.md#核对汇总结果)时忽略历史 PlasMAAG 文件。`binning_summary.tsv` 只汇总 MOB-recon，相关的 `plasmaag_*` 列、`plasmaag_per_sample.tsv` 和 `plasmaag_overlap_summary.json` 不再生成 |
| 使用启动镜像内置的流程 | 更新或重建 [`runner`](containers/README.zh-CN.md)。同时升级到更名后的版本时，核对上表的任务镜像标签 |

### 其他近期变化

- **2026-12-24**　[报告图册](docs/guides/figures.zh-CN.md)支持查看和下载统计图。[Docker 工作流](containers/README.zh-CN.md#ci-和发布)可在检查通过后向 GHCR 发布镜像。
- **2026-12-14**　[候选判定](docs/reference/parameters.zh-CN.md#候选判定)默认采用分层方法。比较不同版本的结果时，先核对各次运行记录中的判定方法。
