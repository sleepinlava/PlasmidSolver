# 开发指南

[文档首页](../README.zh-CN.md) / 开发 · [English](README.md)

[项目计划与看板](project.zh-CN.md) · [代码存放与命名](repository.zh-CN.md) · [贡献与评审](../../CONTRIBUTING.zh-CN.md) · [变更记录](../../CHANGELOG.zh-CN.md)

主流程从 [main.nf](../../main.nf) 开始。要追溯某项输出，可先找到所选平台的子流程，
再定位写出文件的进程。部分进程的输出目录由 [conf](../../conf/) 中的配置指定。

## 仓库结构

| 想查找的内容 | 从这里开始 |
| --- | --- |
| 参数默认值与运行环境 | [nextflow.config](../../nextflow.config) |
| 平台选择与样本表校验 | [main.nf](../../main.nf) 和[样本 ID 校验](../../subworkflows/sample_id_validation.nf) |
| 工具之间如何传递数据 | [平台差异](../guides/workflow.zh-CN.md#平台差异)和[子流程](../../subworkflows/) |
| 进程定义与调用命令 | [项目模块](../../modules/)、[仓库中的 nf-core 模块](../../modules/nf-core/)及[进程配置](../../conf/) |
| 共享函数与脚本 | [lib](../../lib/) 和 [bin](../../bin/) |
| 输入示例与报告模板 | [assets](../../assets/) |
| 统计图与标签 | [图册程序](../../bin/plot_report.py)、[单表绘图程序](../../bin/plot_table.py)和 [Matplotlib 样式](../../assets/plasmidsolver.mplstyle) |
| 镜像定义与构建目标 | [启动镜像](../../Dockerfile)、[任务镜像](../../containers/)和 [Docker Bake](../../docker-bake.hcl) |
| 回归测试与测试数据 | [tests](../../tests/) |

以 `report/report.html` 中的样本计数为例，从[报告模板](../../assets/plasmid_report.Rmd)
可以找到[报告脚本](../../bin/generate_report.R)生成的汇总数据。
[报告进程](../../modules/cross_sample/report.nf)根据[工作流记录](../../lib/report_events.nf)整理输入。
核对某次报告的实际输入时，应查看该次运行的清单，输出目录里可能留有其他运行的文件。

## 追溯图表来源

[队列流程](../../subworkflows/cross_sample.nf)选择用于绘图的数值表。
[报告事件](../../lib/report_events.nf)将文件与来源进程名和输出名关联。
绘图程序根据 `CHANNELS` 中的对应关系读取 `files` 字段指向的暂存文件。

例如，`STATISTICS_INPUTS` 的 `plasmids` 输出用于绘制 `abundance` 相关图表。
配对图缺失时，先在 `report/report_inputs.json` 中查找这条记录，再检查
`report/figures/index.json` 的 `notes`。[绘图参考](../reference/figures.zh-CN.md)列出了独立绘图参数与数据表的对应关系。

## 核对软件版本

- [modules.json](../../modules.json)记录引入 nf-core 模块时的上游版本。各模块另行声明软件依赖。例如 [fastp 环境文件](../../modules/nf-core/fastp/environment.yml)固定了 fastp 1.3.6，[进程定义](../../modules/nf-core/fastp/main.nf)中还声明了对应容器。
- [envs](../../envs/)保存项目环境定义和部分锁定文件。[r_analysis.yml](../../envs/r_analysis.yml) 中的 `r-base>=4.3` 等范围约束允许安装多个不同版本。[containers](../../containers/)保存部分镜像的构建文件。
- 已完成的任务可查看 `report/methods.md` 和 `report/report_data.json` 中的运行记录。建议随报告保留代码版本和另行准备的资源版本。

## 运行专项测试

在仓库根目录执行以下三组测试，输入均为本地测试数据。报告测试需要 `Rscript`、
`jsonlite` 和 `digest`。绘图测试需要 Python 3.10 及以上版本、NumPy、SciPy、Matplotlib 和 Pillow。

```bash
python3 -B -m unittest discover -s tests -p test_statistics_input_validation.py
python3 -B -m unittest discover -s tests -p test_generate_report.py
python3 -B -m unittest discover -s tests -p test_report_plots.py
```

确认当前环境可使用 Nextflow 和[报告环境](../../envs/r_analysis.yml)中的工具，
再指定一个新的工作目录执行集成测试。

```bash
python3 -B tests/run_report_inputs.py --work-dir results/report-check
```

[测试脚本](../../tests/run_report_inputs.py)检查延迟到达的输入、缓存复用、输入变更、
关闭绘图和上游故意失败五种情况。最后一种情况下，上游任务失败且未发布报告才算通过。
各项测试记录见 `results/report-check/run.json`。

更大范围的测试见 [mock 工作流测试](../../tests/mock_e2e/README.md)和
[nf-test 测试集](../../tests/nf-test/README.md)。模拟工具用于检查工作流行为。
真实工具能否运行、结果准确性如何，需要分别验证。

## Docker 检查与发布

[Docker 工作流](../../.github/workflows/docker.yml)构建五个 Linux AMD64 镜像。
[冒烟测试](../../tests/docker/smoke.sh)检查打包文件、运行配置和任务依赖。
[报告测试](../../tests/docker/report.sh)使用固定输入运行 Nextflow 报告任务，
核对任务镜像、报告文件及样本计数图。发布条件和本地镜像标签见
[CI 和发布](../../containers/README.zh-CN.md#ci-和发布)。

## 版本发布与回退

只有公开仓库中与清单一致的正式版本标签通过检查后才发布镜像。
拉取请求与手动运行只测试镜像，分支推送不会变动 `latest`。
[Docker 工作流](../../.github/workflows/docker.yml)完成后，由发布负责人创建 GitHub Release。
使用以下清单记录决策和结果。

1. **合并前**核对范围、破坏性变更、[中英文变更记录](../../CHANGELOG.zh-CN.md)与迁移说明。记录可恢复的旧提交、镜像摘要及配套配置版本。
2. **决定版本前**核对候选提交、[清单版本](../../nextflow.config)、拟用标签和相关测试证据。列明漏测范围与剩余风险。决定暂缓时记录原因和复查条件。
3. **推送后**核实实际提交、Actions 运行和发布步骤，逐个记录镜像摘要。将成功发布的版本、日期和升级说明写入变更记录。单独注明 GitHub Release 是否已创建。
4. **需要回退时**，若出现错误输出、镜像不可用或意外的兼容性问题，暂停推广该版本，及时告知用户影响范围。保留原标签和已有结果，在独立目录核对上一个已验证提交、对应镜像和配置，确认恢复后更新通知。

可将以下摘要附在对应工作项中，私有证据仅记录脱敏结论。

> 日期与负责人 · 发布或暂缓及理由 · 范围与提交 · 版本与标签 · 验证链接及缺口 · 镜像摘要 · 回退目标和核实结果 · 后续事项

若已影响用户，按时间记录影响、发现方式、处置过程、恢复证据和促成问题的条件。
复盘关注可改进的流程，为每项预防措施指定负责人、复查日与完成依据，关联到[看板](project.zh-CN.md)。
这些做法参考 Google SRE 的[发布工程](https://sre.google/sre-book/release-engineering/)与[无责复盘](https://sre.google/sre-book/postmortem-culture/)。

## 维护文档

保持[英文](../README.md)和[中文](../README.zh-CN.md)入口同步。
调整默认值时检查[资源模板](../getting-started/resources.example.config)和[参数参考](../reference/parameters.zh-CN.md)。
更改发布文件时检查[输出参考](../reference/outputs.zh-CN.md)。
