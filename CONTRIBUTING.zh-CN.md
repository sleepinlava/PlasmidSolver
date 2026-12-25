# 参与 PlasmidSolver

[项目看板](docs/development/project.zh-CN.md) · [开发指南](docs/development/README.zh-CN.md) · [变更记录](CHANGELOG.zh-CN.md) · [English](CONTRIBUTING.md)

修正错字或失效链接可以直接提交小型 PR。涉及默认行为、输出格式或发布方式的变更，
先在[已有议题](https://github.com/sleepinlava/PlasmidSolver/issues)中查重，写清用户影响和验收办法。
以下为项目协作约定，优先级和状态可直接写在正文中。

## 提出与认领

- [缺陷报告](.github/ISSUE_TEMPLATE/bug_report.md)写明版本、最小复现、期望与实际结果。用模拟示例或公开测试数据。
- [变更提案](.github/ISSUE_TEMPLATE/change_request.md)说明谁会受益、范围、替代方案和可核对的结果。
- 公共记录中避免出现真实样本信息、资源配置、凭据、集群地址、原始日志或未公开的研究材料。遇到敏感问题，通过受限渠道联系维护者。

维护者按用户影响和可恢复性排优先级。**紧急**用于疑似错误结果、数据泄露或无法恢复的回归，先暂停受影响的交付并核实范围。
**本期**用于妨碍当前目标的事项。其他改进进入**候选**。测试集中的 P0 至 P4 表示测试层级。

| 状态 | 负责角色 | 要记录的结果 |
| --- | --- | --- |
| 待评估 | 维护者 | 明确优先级、范围和一个可验证的结果，重复项链接原记录后关闭 |
| 待认领 | 贡献者 | 认领时写明负责人、依赖、预计复查日和验证方式 |
| 进行中 | 工作项负责人 | 将一个可独立评审的改动连同验证结果或未覆盖范围交给评审者 |
| 评审中 | 评审者与作者 | 核实验收条件，解决阻塞问题，记录评审结论 |
| 已完成 | 负责人 | 关联已合并的 PR 或已接受的文档、决策和证据，更新看板与后续事项 |

看板可用“待决策”或“等待某里程碑”标注阻塞。记录原因、解除条件、跟进人和下一次复查日。
范围有争议时，列出证据与取舍交维护者裁决。
涉及兼容性或跨模块设计的决策可按以下格式记入提案，并从看板链接。

> 编号与状态 · 日期与决定人 · 用户问题与非目标 · 备选方案及代价 · 选择与理由 · 验收与回退 · 后续工作项

## 提交与评审

按[代码存放与命名指南](docs/development/repository.zh-CN.md)组织文件，在仓库根目录执行
`python3 -B tests/test_repository_layout.py -v` 检查目录和名称。
分享前分别对工作区和暂存区执行[隐私检查](docs/development/repository.zh-CN.md#公开范围检查)。
公开附件不得包含原始日志或整个工作目录。

每个 [PR](.github/pull_request_template.md)解决一个问题，同步相关测试和文档。
标题沿用仓库习惯，例如 `docs(report): clarify figure downloads`。
正文写清原因和可观察的变化，破坏兼容性时补充迁移与回退说明。

| 改动范围 | 评审时核对的证据 |
| --- | --- |
| 仅文档 | 核对链接、锚点、示例与中英文对应段落，说明未运行的软件测试 |
| 参数、默认值、输出或批次表 | 对照[参数](docs/reference/parameters.zh-CN.md)、[输出](docs/reference/outputs.zh-CN.md)和[批次说明](docs/guides/batches.zh-CN.md)，列出旧用法与新行为的回归结果 |
| 报告或绘图 | 按[开发指南](docs/development/README.zh-CN.md#运行专项测试)选择相关专项或集成检查，核对受影响的报告内容 |
| 工作流或依赖 | 说明[模拟测试](tests/mock_e2e/README.md)和[分级测试](tests/nf-test/README.md)各自覆盖的行为，单列真实工具验证结果 |
| 容器或发布流程 | 附上[镜像检查](containers/README.zh-CN.md#ci-和发布)记录和受影响镜像，说明是否实际发布 |

记录提交号、环境、检查范围、结果与证据。区分通过、失败、环境阻塞和未执行。
模拟检查、真实工具执行和准确性评估各有独立的证据范围。

请熟悉相应模块的评审者优先核对正确性、复杂度、兼容性、测试和文档。
指出阻塞问题时说明具体影响和验收条件，非阻塞建议标为 `Nit`。
单人维护时如实标记自查，并列出待独立核对的部分。
创建正式版本标签前核对[发布规则](docs/development/README.zh-CN.md#版本发布与回退)。

评审方式参考 Google Engineering Practices 的[小型变更](https://google.github.io/eng-practices/review/developer/small-cls.html)
和[评审标准](https://google.github.io/eng-practices/review/reviewer/standard.html)。
