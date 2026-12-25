# 安装与配置

[文档首页](../README.zh-CN.md) / 入门 · [English](installation.md)

PlasmidSolver 可从项目源码目录直接启动。下文以 Conda 为例，所有命令都在包含
[`main.nf`](../../main.nf) 和 [`nextflow.config`](../../nextflow.config) 的仓库根目录执行。

## 检查运行环境

按照 [Nextflow 安装指南](https://docs.seqera.io/nextflow/install)准备 Nextflow
及兼容的 Java 运行环境。项目此前的验证记录使用过 Nextflow 26.10.0 和 Java 21。
先确认本机版本，再读取项目配置。

```bash
java -version
nextflow -version
nextflow config -profile conda -flat .
```

使用仓库默认配置时，输出中应包含以下几行。

```text
params.platform = 'illumina'
params.report_plots = true
params.plasmid_detection_tools = ['genomad', 'plasme', 'plasx', 'platon']
params.consensus_method = 'tiered'
params.plasmid_binning_tools = []
conda.enabled = true
```

这一步只解析配置，不会安装工具、读取数据库或校验样本表。

## 选择运行环境

| Profile | 需要准备的环境 |
| --- | --- |
| `conda` 或 `mamba` | 安装对应的包管理器。Nextflow 使用 [envs](../../envs/) 和 [nf-core 模块](../../modules/nf-core/)中的环境文件。 |
| `docker` | 准备[项目镜像](#docker)和用于启动任务容器的 Docker 环境。 |
| `podman` 或 `singularity` | 逐个核对模块的运行时与镜像声明。Docker 专用的配置仅在 `docker` 下生效。 |

Profile 决定如何提供软件，输入平台决定实际调用哪些程序。使用 POD5 时，任务环境的
`PATH` 中需有 `dorado`。默认混合组装器依赖单独安装的 `OPERA-MS.pl`。
[HiFi 组装模块](../../modules/assembly/hifiasm_meta.nf)仅声明了 Conda 环境。

[测试配置](../../conf/test.config)使用专用测试数据，且会改变工具组合。
分析自己的数据时，请使用上表中的运行环境。

## Docker

[Docker 指南](../../containers/README.zh-CN.md)列出了 Linux x86-64 下的五个本地镜像标签、
构建命令和验证方法。旧镜像用户请先查看[本地标签迁移说明](../../containers/README.zh-CN.md#本地镜像迁移)。
根据 Nextflow 的运行位置选择启动方式。

- **在宿主机上运行**时，使用本机安装的 Nextflow 和 `-profile docker`，可从仓库根目录检查最终配置。
- **在启动容器中运行**时，`plasmidsolver:local` 提供 Nextflow、Java、项目源码和 Docker 客户端。默认命令打印配置。正式运行时请按[挂载说明](../../containers/README.zh-CN.md#运行和挂载)操作，确保任务容器能访问相同路径。

```bash
nextflow config -profile docker -flat .
```

检查输出中是否有 `docker.enabled = true`。Docker 配置为 `PLASX_ANNOTATE` 和 `PLASX`
分别指定 `plasmidsolver-plasx-anvio:latest` 和 `plasmidsolver-plasx:latest`。尚未构建镜像时，
配置也会显示这些名称。如果使用旧启动镜像内置的流程，请[更新启动镜像](../../containers/README.zh-CN.md)以使用已停用 PlasMAAG 的版本。
如果本地镜像构建于加入[报告绘图](../guides/figures.zh-CN.md)功能之前，
请重新构建 `runner` 和 `r-analysis` 两个目标。

## 配置本地资源

仓库包含工作流源码和环境定义。数据库、模型和工具源码目录需另行准备。
首次使用时复制[资源配置模板](resources.example.config)，然后编辑副本。

```bash
cp -i docs/getting-started/resources.example.config resources.config
```

把示例路径替换为计算任务能够访问的绝对路径。默认工具组合会用到下列资源。

| 使用方 | `resources.config` 中的参数 |
| --- | --- |
| geNomad 和 Platon | `genomad_db`、`platon_db` |
| PLASMe | 数据库 `plasme_db` 和源码目录 `plasme_dir` |
| PlasX | 源码目录 `plasx_anvio_source`、`plasx_source`，数据目录 `plasx_cog_db`、`plasx_pfam_db`、`plasx_profiles`。`plasx_model` 应指向系数表**文件**。 |
| 分型和注释 | `mob_suite_db`、`bakta_db` 和指向已准备版本目录的 `amrfinderplus_db` |
| 群落分析 | 读段模式需要 `metaphlan_db`，`assembly` 模式可以省略该项。 |

检查最终生效的路径是否与修改后的文件一致。

```bash
nextflow -c resources.config config -profile conda -flat .
```

如果输出中仍出现 `/src/` 等示例路径，请确认加载的是刚刚修改的配置文件。
正式启动时，[流程入口](../../main.nf)还会校验必填参数及部分文件的类型。

**下一步** · [准备样本表并运行 PlasmidSolver](quickstart.zh-CN.md)
