# 可视化 Catchpoint、PagerDuty 与 Amazon DynamoDB 数据：Grafana Enterprise 数据源插件新动向

> 原文标题：Visualize Catchpoint, PagerDuty, and Amazon DynamoDB data: what’s new in Grafana Enterprise data source plugins
> 原文链接：https://grafana.com/blog/visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins/
> 发布日期：2024-09-05

---


## 核心要点

- 1. 成为一个为项目召集协作者的场所 2. 促进 Grafana Labs 就插件能否进入我们的插件目录给出更早、更透明的反馈 3. 帮助推广你即将推出的插件
- 1. Test = 跟踪与端点性能测试相关的关键指标，例如响应时间与停机时间
- 2. RUM = 可视化与真实用户监控以及网站、应用终端用户体验相关的指标
- 3. SLO = 监控与你组织关键服务水平目标（SLO）相关的指标
- 使用 Grafana 转换，还可以把事故数据组合起来，查看重要统计值，例如平均解决时间与优先级水平（P1、P2 等）

## 导读

作为 Grafana Labs 大帐篷（big tent）理念的一部分，我们相信无论数据存放在哪里，你都应该能够访问它并从中得出有意义的洞察。（全文分 2 个小节展开。）

---

我们坚持这一理念的方式之一，就是我们的 Grafana Enterprise 数据源。它们可在 [Grafana Enterprise](https://grafana.com/products/enterprise/?pg=blog&plcmt=body-txt) 与 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)（包括我们慷慨的[永久免费套餐](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)）中使用，Enterprise 数据源插件让你能从 Grafana 内部连接到外部系统，从而用你已熟悉、喜爱的 Grafana 仪表盘可视化来自各类来源的数据。

Grafana Enterprise 数据源也由 Grafana Labs 维护与支持——这意味着它们省掉了你在内部自建自维护插件的开销。

「Enterprise 插件的好处之一是，我们可以弃用[已有的插件]，直接利用 Grafana Cloud 的产品能力，并且需要自己拥有和维护的代码更少，」在线时尚美妆零售商 ASOS 的首席主任工程师（Lead Principal Engineer）[Dylan Morley 这样说](https://grafana.com/success/asos/?pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)。

我们目前提供[30 多个 Enterprise 数据源](https://grafana.com/grafana/plugins/data-source-plugins/?enterprise=1%2F%3Fpg&plcmt=body-txt&pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins)，并持续扩充阵容，让你能连接并可视化所有常用的数据源。

本篇博文中，我们将重点介绍我们最近推出的三个 Enterprise 数据源——**Catchpoint**、**PagerDuty** 与 **Amazon DynamoDB**——并分享关于新的数据源公开路线图的细节。

## Enterprise 数据源聚焦：Catchpoint、PagerDuty 与 Amazon DynamoDB

### Catchpoint

[Catchpoint](https://www.catchpoint.com/) 是一个数字体验监控平台，提供对互联网栈（internet stack）性能与可用性的实时洞察，让你能主动发现并解决问题。借助 [Catchpoint Enterprise 数据源](https://grafana.com/solutions/catchpoint/visualize/?pg=blog&plcmt=body-txt)，你可以在 Grafana 中查询并可视化来自该平台的数据。

该数据源目前处于 public preview，具体允许你针对 Catchpoint 执行以下三类查询：

1. `Test` = 跟踪与端点性能测试相关的关键指标，例如响应时间与停机时间。
2. `RUM` = 可视化与真实用户监控以及网站、应用终端用户体验相关的指标。
3. `SLO` = 监控与你组织关键服务水平目标（SLO）相关的指标。

我们计划后续对 Catchpoint Enterprise 数据源做更多增强，包括支持更多查询类型、为查询增加更多参数，敬请期待。同时，你可以查看我们的[技术文档](https://grafana.com/docs/plugins/grafana-catchpoint-datasource/latest/?pg=blog&plcmt=body-txt)了解更多。

### PagerDuty

借助现已正式可用（generally available）的 [PagerDuty Enterprise 数据源](https://grafana.com/solutions/pagerduty/visualize/?pg=blog&plcmt=body-txt)，你可以轻松查询并可视化来自 [PagerDuty](https://www.pagerduty.com/) 事故响应与管理平台的数据。

该插件支持运维人员的两个特定操作：

1. **List incidents（列出事故）**：让你查看最长六个月时间跨度内所有现存事故的列表
2. **Get an incident（获取单个事故）**：让你查看与单个事故相关的详细数据

列出所有事故时，查询默认使用 `${__from:date}` 与 `${__to:date}` 作为 `Since` 与 `Until` 参数，这会抓取在仪表盘所选时间范围内创建的事故。你可以提供额外参数，例如事故紧急度或状态、服务 ID 与团队 ID。使用 Grafana [转换](https://grafana.com/docs/grafana/latest/panels-visualizations/query-transform-data/transform-data/?pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)，还可以把事故数据组合起来，查看重要统计值，例如平均解决时间与优先级水平（P1、P2 等）。

查询单个事故的数据时，你只需填入事故 ID。

该插件还让你用[注解（annotations）](https://grafana.com/docs/grafana/latest/dashboards/build-dashboards/annotate-visualizations/?pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)来可视化事故，这样你就能把事故与 Grafana 仪表盘上的其他监控数据关联起来，帮助定位根因、评估事故影响，并对历史数据做更深入的分析。

想进一步了解 PagerDuty Enterprise 数据源，请参阅我们的[技术文档](https://grafana.com/docs/plugins/grafana-pagerduty-datasource/latest/?pg=blog&plcmt=body-txt)。

### Amazon DynamoDB

你现在可以使用 [Amazon DynamoDB 的 Grafana Enterprise 数据源](https://grafana.com/solutions/amazon-dynamodb/visualize/?pg=blog&plcmt=body-txt)，在 Grafana 仪表盘中快速查询并可视化来自 [Amazon DynamoDB](https://aws.amazon.com/dynamodb/)（AWS 云中的无服务器 NoSQL 数据库服务）的数据。

该数据源现已正式可用，支持 [PartiQL](https://partiql.org/)——一种表达力强的、兼容 SQL 的查询语言，用于在 Amazon DynamoDB 中选择、插入、更新与删除数据。它还提供编辑器，可对你的 PartiQL 语句做格式化与语法着色。

上手 DynamoDB 数据源最简单的方式是试用 [AWS 的「Tic-Tac-Toe」示例应用](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TicTacToe.html)。先在配置页设置你的数据库凭据。

跑通之后，按 [AWS 文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TicTacToe.html)所述运行该应用。然后测试你是否有访问权限，并开始对你的 DynamoDB 实例运行查询。

要启用该插件的时间序列可视化选项，请在查询中添加 datetime 字段类型，它将作为时间戳使用。

想了解更多，请查看我们的[技术文档](https://grafana.com/docs/plugins/grafana-dynamodb-datasource/latest/?pg=blog&plcmt=body-txt)。

## 我们新的数据源公开路线图

我们持续投入创建新数据源，这支撑着我们的大帐篷理念——为用户提供完全的灵活性，让他们自由选择使用哪些工具、数据存放在哪里。我们相信，公开地共同构建是做出有用工具的最佳方式，也相信我们的全球社区能以超乎我们想象的方式改进与扩展 Grafana。

为此，我们为 Grafana、我们的合作伙伴与社区正在构建的数据源插件创建了一份新的[公开路线图](https://github.com/orgs/grafana/projects/619/views/1?pane=info)。所有 Grafana 用户现在都能看到我们当前的插件开发计划，也可以[请求新插件](https://github.com/grafana/grafana/issues/new?assignees=&labels=area%2Fdatasource%2Ctype%2Fnew-plugin-request&projects=&template=3-data_source_request.yaml&title=%5BNew+Data+Source%5D%3A+%3Cname-of-service%3E)、为已有请求投票，或评论提出想法与需求。

通过这份公开路线图，我们希望提供一个清晰的反馈渠道，帮助我们确定优先支持哪些项目与服务。对于高产插件开发者这一宝贵社区，我们希望这份公开路线图达成三个具体目标：

1. 成为一个为项目召集协作者的场所
2. 促进 Grafana Labs 就插件能否进入我们的[插件目录](https://grafana.com/grafana/plugins/?pg=blog&plcmt=body-txt)给出更早、更透明的反馈
3. 帮助推广你即将推出的插件

路线图与新数据源请求的链接已[添加到](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-24-roadmap-for-new-data-sources/?pg=blog&plcmt=body-txt) Grafana Cloud 的 [**Connections**](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-24-roadmap-for-new-data-sources/?pg=blog&plcmt=body-txt) [视图](https://grafana.com/docs/grafana-cloud/whats-new/2024-07-24-roadmap-for-new-data-sources/?pg=blog&plcmt=body-txt)中，并自 [Grafana 11.2 发布](https://grafana.com/blog/2024/08/28/grafana-11.2-release-all-the-new-features/?pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)起在 OSS 与 Grafana Enterprise 中可用。我们会在未来几个月持续更新与演进这份路线图，包括探索让社区成员从 GitHub 之外参与、以及直接在 Grafana 内提交请求与投票的方式。

[流水线视图（pipeline view）](https://github.com/orgs/grafana/projects/619/views/1)让你按插件最可能以哪种[签名级别（signature level）](https://grafana.com/legal/plugins/?pg=visualize-catchpoint-pagerduty-and-amazon-dynamodb-data-whats-new-in-grafana-enterprise-data-source-plugins&plcmt=in-text)交付来查看插件——例如它们是否需要 Enterprise 插件许可。[按目标季度](https://github.com/orgs/grafana/projects/619/views/3)与[按状态](https://github.com/orgs/grafana/projects/619/views/4)视图则展示了哪些插件即将到来、哪些正在积极开发中。

希望你觉得这份路线图有用，我们期待听到你的反馈！

*上手我们的 Enterprise 数据源插件最简单的方式是在* *[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**。我们提供慷慨的永久免费额度，包含供 3 个活跃用户访问 Enterprise 数据源的权限。如果你还没注册，* *[今天就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

下图示意本篇介绍的三个 Enterprise 数据源及路线图的运作方式：

```
  ┌───────────────────────────────────────────────────────────────┐
  │                    Grafana（Enterprise / Cloud）              │
  │  ┌─────────────────────────────────────────────────────────┐  │
  │  │  仪表盘 / 面板 / 注解                                    │  │
  │  └───────┬──────────────────┬──────────────────┬───────────┘  │
  │          │                  │                  │              │
  │          ▼                  ▼                  ▼              │
  │  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐      │
  │  │  Catchpoint  │   │   PagerDuty  │   │ Amazon       │      │
  │  │  数据源      │   │   数据源     │   │ DynamoDB 数据│      │
  │  │ public       │   │ GA           │   │ 源 GA        │      │
  │  │ preview      │   │              │   │              │      │
  │  └──────┬───────┘   └──────┬───────┘   └──────┬───────┘      │
  └─────────┼──────────────────┼──────────────────┼───────────────┘
            ▼                  ▼                  ▼
  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
  │ 三类查询：       │ │ 两个操作：       │ │ PartiQL 查询     │
  │  ① Test          │ │  ① List incidents│ │ · select/insert  │
  │  ② RUM           │ │  ② Get incident  │ │ · update/delete  │
  │  ③ SLO           │ │                  │ │                  │
  │                  │ │ 默认时间参数：   │ │ 编辑器：格式化 + │
  │ 后续：更多查询、 │ │  ${__from:date}  │ │ 语法着色         │
  │ 更多参数         │ │  ${__to:date}    │ │                  │
  │                  │ │ 最长 6 个月窗口  │ │ 时间序列可视化： │
  │                  │ │ → 可用于注解     │ │ 需加 datetime 字段│
  └──────────────────┘ └──────────────────┘ └──────────────────┘

  数据源公开路线图（GitHub Projects #619）
  ┌───────────────────────────────────────────────────────────────┐
  │  三个视图                                                     │
  │    · Pipeline view      → 按签名级别（是否需 Enterprise 许可）│
  │    · By target quarter  → 即将到来的插件                      │
  │    · By status          → 正在开发中的插件                    │
  │  社区可做                                                     │
  │    · 查看当前计划                                             │
  │    · 提交新插件请求（issue 模板）                             │
  │    · 给已有请求投票 / 评论                                    │
  │  入口：Grafana 11.2+ 的 Connections 视图                      │
  └───────────────────────────────────────────────────────────────┘
```

> 💡 **译注**：三个插件的成熟度并不一致，文中明确标了：Catchpoint 是 **public preview**，PagerDuty 与 DynamoDB 已 **generally available（GA）**。PagerDuty 查询里出现的 `${__from:date}` / `${__to:date}` 是 Grafana 的**内建时间变量**，会在查询时被替换为仪表盘当前选择的起止时间，这样事故列表就能自动跟随仪表盘的时间范围，不必手填日期。另一个实用点是「注解（annotations）」：它把外部事件以竖线标记画在面板上，让你能直观看出「那次事故发生时，指标正在发生什么」，这是把事故管理与指标监控做关联分析的常用手段。关于路线图里的 **signature level**，指的是插件的签名级别——Grafana 对插件有不同签名层级，其中部分层级（如需要私有签名或企业许可的）意味着该插件只能用于 Grafana Enterprise/Cloud，这也是判断「这个插件我能不能用」的关键依据。

---

## 总结

**关键结论**

- 1. 成为一个为项目召集协作者的场所 2. 促进 Grafana Labs 就插件能否进入我们的插件目录给出更早、更透明的反馈 3. 帮助推广你即将推出的插件
- 1. Test = 跟踪与端点性能测试相关的关键指标，例如响应时间与停机时间
- 2. RUM = 可视化与真实用户监控以及网站、应用终端用户体验相关的指标

**行文脉络**

- Enterprise 数据源聚焦：Catchpoint、PagerDuty 与 Amazon DynamoDB
- 我们新的数据源公开路线图

*（本段由正文结构与核心要点自动整理。）*
