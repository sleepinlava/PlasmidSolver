# PlasmidSolver 代码存放与命名

[开发指南](README.zh-CN.md) · [贡献与评审](../../CONTRIBUTING.zh-CN.md) · [迁移说明](../../CHANGELOG.zh-CN.md) · [English](repository.md)

项目名称、报告标题和 Nextflow 的 `manifest.name` 统一写作 **PlasmidSolver**。
包、容器和项目维护的 Conda 环境使用小写前缀 `plasmidsolver-`，测试环境变量使用
`PLASMIDSOLVER_`。用户设置的 `project_name` 标识一次分析，保留用户填写的名称。

## 新文件放在哪里

| 用途 | 位置与命名 | 仓库示例 |
| --- | --- | --- |
| 公开入口和主配置 | 根目录保留启动入口、项目元数据、构建文件和协作说明 | [main.nf](../../main.nf)、[nextflow.config](../../nextflow.config) |
| 多个步骤的编排 | `subworkflows/<职责>.nf` | [cross_sample.nf](../../subworkflows/cross_sample.nf) |
| 项目进程 | `modules/<领域>/<职责>.nf`，沿用已有领域目录 | [report.nf](../../modules/cross_sample/report.nf) |
| 共享逻辑与任务脚本 | Nextflow 函数和 Groovy 类放 `lib/`，任务调用的独立脚本放 `bin/` | [report_events.nf](../../lib/report_events.nf)、[generate_report.R](../../bin/generate_report.R) |
| 配置、环境与镜像 | 运行配置放 `conf/`，项目环境与锁文件放 `envs/`，任务镜像放 `containers/` | [test.config](../../conf/test.config)、[r_analysis.yml](../../envs/r_analysis.yml)、[Dockerfile.r-analysis](../../containers/Dockerfile.r-analysis) |
| 模板、示例与文档 | 随流程分发的模板放 `assets/`，可公开示例放 `examples/`，指南放 `docs/` | [报告模板](../../assets/plasmid_report.Rmd)、[示例图册](../../examples/statistical_figures/README.md) |
| 验证与基准 | 测试驱动放 `tests/`，测试工作流放 `tests/nextflow/`，分级套件放 `tests/nf-test/`，内部基准仅保存在 Git 忽略的 `benchmark/` | [报告测试](../../tests/test_generate_report.py)、[测试分级](../../tests/nf-test/README.md) |

`bin/` 只收录主流程直接使用的脚本及其运行时依赖。独立工具、运维脚本、历史回放和原始记录保留在受限目录。
新增流程依赖时，同步核对 [Docker 白名单](../../.dockerignore)。仓库测试会检查脚本引用及白名单是否一致。

## 公开范围检查

真实输入、分组映射、样本登录号、逐样本结果与原始日志仅在受限环境保存。
真实标识与分组保留在受限目录。公开示例使用合成名称，发布内容从审核过的独立检出生成。

```bash
python3 -B tools/check_repository_privacy.py
python3 -B tools/check_repository_privacy.py --staged
```

第一条检查当前文件和未忽略的新文件，第二条读取暂存区的实际内容。
可用 `git config --local core.hooksPath .githooks` 启用[提交前检查](../../.githooks/pre-commit)。
已有钩子时，在现有流程中加入第二条命令。提交前人工复核文件列表和示例。
仅从复核过的 Git 树生成归档，禁止直接打包工作目录。发现外泄时，通过私有渠道联系维护者，
仅提供脱敏位置和类别。按 [GitHub 处置指南](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)核查历史副本。

## 怎样命名

- Python、R、Shell、Perl 和 Nextflow 源文件使用小写下划线，例如 `plot_report.py`。脚本名说明动作与对象，保持 `.R`、`.sh` 等扩展名。
- Python 函数和变量采用 `snake_case`，类采用 `UpperCamelCase`，常量采用 `UPPER_SNAKE_CASE`。Groovy 类名与文件名一致，例如 [ResourceIdentity.groovy](../../lib/ResourceIdentity.groovy)。
- Nextflow 命名工作流和进程使用 `UPPER_SNAKE_CASE`。参数沿用 `snake_case`。脚本输入以用途命名，例如 `prepare_prodigal_inputs_script`，避免编号。重命名输入时核对 `stageAs` 和适配元数据。
- 测试文件使用 `test_<主题>.py`，独立执行驱动使用 `run_<场景>.py`。nf-test 沿用 `nodes-<领域>-<工具>.nf.test` 等套件约定。
- 环境文件名用下划线，环境名用连字符，例如 `r_analysis.yml` 对应 `plasmidsolver-r-analysis`。保留上游提供的环境名和已锁定的文件名。
- 文档文件名使用小写英文和连字符，中文页增加 `.zh-CN`。保留 `README.md` 等惯用入口名称。

## 移动或改名时

1. 查找调用点、测试、环境引用、中英文文档，以及 [Docker 打包范围](../../.dockerignore)和[构建清单](../../docker-bake.hcl)。
2. 区分内部重命名和用户接口变化。保持入口、参数、输出文件和列名稳定。必要的迁移写入[变更记录](../../CHANGELOG.zh-CN.md)。
3. [nf-core 模块](../../modules/nf-core/)沿用上游结构，核对 [modules.json](../../modules.json) 中的来源。只调整项目维护的适配部分，保留上游许可证和历史快照。
4. 在仓库根目录执行 `python3 -B tests/test_repository_layout.py -v`，再按[改动范围](../../CONTRIBUTING.zh-CN.md#提交与评审)选择相应测试。

[仓库检查](../../.github/workflows/repository.yml)在 PR、推送至 `main` 和手动触发时运行。
检查覆盖隐私规则、主要源码路径、项目标识、环境引用、镜像输入和本地镜像标签。
Docker 工作流在构建前也执行隐私和打包检查。CI 接收推送后才运行，提交前仍需本地复核。

语言与评审约定参考 Google 的 [Python](https://google.github.io/styleguide/pyguide.html)、
[Shell](https://google.github.io/styleguide/shellguide.html)、
[文档文件名](https://developers.google.com/style/filenames)和[代码评审](https://google.github.io/eng-practices/review/reviewer/looking-for.html)指南。
目录划分、Nextflow 和测试规则依据本项目的运行与打包方式制定。
