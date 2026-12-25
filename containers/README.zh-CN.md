# Docker 构建与验证

[English](README.md) · [项目首页](../README.zh-CN.md) · [GitHub Actions](../.github/workflows/docker.yml)

在 Linux x86-64 上安装 Docker Engine、Buildx、Git 和 Python 3。以下命令在仓库根目录执行。
[构建清单](../docker-bake.hcl)使用 `linux/amd64`，与项目的 Linux 64 位依赖锁文件一致。

```bash
docker buildx bake --load
tests/docker/smoke.sh
tests/docker/report.sh
```

| Bake 目标 | 本地镜像 | 用途 |
| --- | --- | --- |
| `runner` | `plasmidsolver:local` | 流程源码、Nextflow 26.10.0、Java 和 Docker CLI |
| `r-analysis` | `plasmidsolver-r-analysis:latest` | R 分析、HTML 报告和 Python 统计绘图 |
| `plasme` | `plasmidsolver-plasme:1.1` | PLASMe 的 CPU 运行环境 |
| `plasx-anvio` | `plasmidsolver-plasx-anvio:latest` | PlasX 注释环境 |
| `plasx` | `plasmidsolver-plasx:latest` | PlasX 预测环境 |

只检查流程打包时，可以执行 `docker build -t plasmidsolver:local .` 和
`docker run --rm plasmidsolver:local`。默认命令打印镜像内的 Docker 配置。
单独重建任务镜像可用 `docker buildx bake --load r-analysis` 等命令。

## 本地镜像迁移

项目更名后，启动镜像仍使用 `plasmidsolver:local`。更新或重建它以包含新配置。
四个任务镜像的本地标签统一使用 `plasmidsolver-`，版本后缀不变。已有匹配版本时，
可用 `docker tag <原本地标签> <上表中的新标签>` 添加别名，保留旧标签供以前的版本使用。
没有匹配镜像时按上文构建，或按[发布说明](#ci-和发布)从 GHCR 获取。

冒烟测试会检查项目名，并确认[已停用的 PlasMAAG](../docs/reference/parameters.zh-CN.md#其他分析) 文件和配置已移除。
要验证不同标签的启动镜像，可为两个测试脚本设置 `RUNNER_IMAGE`。

## 运行和挂载

已安装 Nextflow 时，可以直接运行 `nextflow run . -profile docker` 并附上分析参数。
也可以用启动镜像运行当前检出的代码。先准备 `resources.config` 和样本表。
下面的命令假设输入、资源和工作目录都在仓库目录内。外部目录需要逐一增加同路径挂载，例如
`-v /data:/data:ro`。Nextflow 启动的任务容器由宿主机 Docker 管理，宿主机和启动容器必须能以相同的绝对路径访问源码、脚本、数据和工作目录。

```bash
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
  --group-add "$(stat -c %g /var/run/docker.sock)" \
  -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD:$PWD" -w "$PWD" \
  plasmidsolver:local run . -profile docker -c resources.config \
  --platform illumina --samplesheet samples.tsv --outdir results/run1
```

只有可信的源码和镜像才能使用 Docker 套接字，它允许控制宿主机上的容器。
报告测试也会挂载该套接字。首次分析时，Nextflow 会按模块声明拉取其他公共镜像。
数据库、模型、工具源码和样本由用户提供。Dorado、OPERA-MS、hifiasm_meta 和可选的 gplas2 分支等没有声明容器的步骤仍需单独提供可执行环境。

## CI 和发布

每次拉取请求、`v*` 标签推送和手动触发都会构建并测试镜像。冒烟测试核对镜像中的项目文件、Docker 配置、缺少样本表时的报错和任务依赖。报告测试用固定输入运行真实的 Nextflow `REPORT` 进程，并检查任务使用的镜像及 HTML、Markdown、JSON 输出。测试不下载分析数据库，不验证完整样本分析或生物学准确率。

只有向公开仓库推送与清单版本相符的 `v主版本.次版本.修订号` 标签，且镜像检查通过后，才会发布镜像。
请为仓库的 Actions 工作流授予五个包的写权限。启动镜像地址为
`ghcr.io/sleepinlava/plasmidsolver`，任务镜像在此地址后追加 `-<Bake 目标>`。
五个版本标签均推送成功后，工作流再发布 `sha-<完整提交哈希>` 和 `latest`。
若推送失败，工作流将已通过测试但未能上传的镜像保留为一天有效的构建产物。
重试前请核对包权限与摘要。需要复现时使用已核实的摘要拉取，再按上表设置本地标签。
例如，使用当前的 PLASMe 镜像时执行以下命令。

```bash
docker pull ghcr.io/sleepinlava/plasmidsolver-plasme:latest
docker tag ghcr.io/sleepinlava/plasmidsolver-plasme:latest plasmidsolver-plasme:1.1
```
