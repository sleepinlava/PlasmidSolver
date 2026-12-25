# PlasmidSolver 使用文档

[项目首页](../README.zh-CN.md) · [English](README.md)

PlasmidSolver 根据样本表读取测序读段或已有组装，报告各样本中的候选质粒片段。
首次使用可以按顺序阅读入门文档。已有运行结果时，可直接从下表查找对应问题。

## 入门

**预览图表** · 只用 Python 绘图环境即可[从模拟数据生成五张图](guides/figures.zh-CN.md#试用模拟数据)。

1. [安装与配置](getting-started/installation.zh-CN.md)介绍如何检查 Nextflow 运行环境并配置本地资源路径。
2. [第一次运行](getting-started/quickstart.zh-CN.md)以双端读段和已有组装为例，介绍如何填写样本表、启动流程和找到报告。
3. [解读结果](guides/interpretation.zh-CN.md)从一个样本的候选数出发，追溯每条 contig 的判定，再找到共享丰度表中的对应特征。

## 使用指南

| 我想了解 | 阅读章节 |
| --- | --- |
| 如何在本机使用 Docker？ | [选择启动方式与任务镜像](getting-started/installation.zh-CN.md#docker) |
| 提供读段和提供现成组装有什么区别？ | [工作流与平台支持](guides/workflow.zh-CN.md) |
| ONT、HiFi 和混合输入各需要哪些列？ | [各平台的样本表列](getting-started/quickstart.zh-CN.md#样本表列) |
| 一条 contig 为什么入选？ | [候选分层](guides/interpretation.zh-CN.md#候选分层) |
| 我的输入适用哪些分箱工具？ | [可选的质粒分箱](guides/workflow.zh-CN.md#可选的质粒分箱) |
| 怎样在不同样本中找到同一个特征？ | [从单样本片段到共享特征](guides/interpretation.zh-CN.md#从单样本片段到共享特征) |
| 如何解读和导出统计图？ | [查看与重绘统计图](guides/figures.zh-CN.md) |
| 怎样核对多个批次的样本分组？ | [核对已完成的批次](guides/batches.zh-CN.md) |
| 为什么某个结果为空或没有生成？ | [排查缺失结果](guides/interpretation.zh-CN.md#排查缺失结果) |

## 参考手册

- [参数参考](reference/parameters.zh-CN.md)按任务列出默认值、可选值和依赖条件。
- [输出文件](reference/outputs.zh-CN.md)说明各目录的用途、表格字段和状态值。
- [绘图参考](reference/figures.zh-CN.md)列出图表输入、配套表格和显示限制。
- [资源配置模板](getting-started/resources.example.config)列出默认流程需要的本地路径。

## 开发

[开发指南](development/README.zh-CN.md)介绍如何定位模块、核对软件环境和选择测试。
[Docker 构建与验证](../containers/README.zh-CN.md)说明镜像标签、持续集成检查和发布规则。
