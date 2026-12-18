# 如何用 Grafana 可视化 SurrealDB 数据

> 原文标题：How to visualize SurrealDB data with Grafana
> 原文链接：https://grafana.com/blog/how-to-visualize-surrealdb-data-with-grafana/
> 发布日期：2024-03-06

---


## 核心要点

- SurrealDB 在 GitHub 上有超过 24,000 个 star，是一个为构建现代应用的开发者设计的开源数据库
- %3Aquality(90)%2F&w=3840&q=75)
- 细粒度访问控制。 SurrealDB 提供行级、基于权限的访问控制
- 作为监控与可观测性的首选平台，Grafana 多年来一直是你数据可视化的可靠伙伴 —— 部分原因就在于我们始终在寻找新的方式支持用户，无论他们把数据放在哪里
- 这就是为什么我们很兴奋地告诉你最新支持的数据源 —— SurrealDB

## 导读

无论你的数据[在月球上](https://www.linkedin.com/posts/grafana-labs_moonlanding-telemetry-observability-activity-7168727161246351363-AO10)，还是在[你家的地下室](https://grafana.com/blog/2023/05/19/monitoring-a-furnace-with-home-assistant-prometheus-and-grafana/?pg=blog&plcmt=body-txt)，Grafana 都能应付。作为监控与可观测性的首选平台，Grafana 多年来一直是你数据可视化的可靠伙伴 —— 部分原因就在于我们始终在寻找新的方式支持用户，无论他们把数据放在哪里。（全文分 3 个小节展开。）

---

这就是为什么我们很兴奋地告诉你最新支持的数据源 —— [SurrealDB](https://surrealdb.com/)。我们构建了一个实验版本的 [SurrealDB 数据源](https://grafana.com/grafana/plugins/grafana-surrealdb-datasource/?pg=blog&plcmt=body-txt)，帮你把 SurrealDB 的新一代多模态数据库能力与 Grafana 易用的可视化能力结合起来。

我们快速看一下 SurrealDB，并演示直接在 Grafana 中可视化 SurrealDB 数据有多容易。

## SurrealDB 是什么？

SurrealDB 在 [GitHub 上有超过 24,000 个 star](https://github.com/surrealdb/surrealdb/)，是一个为构建现代应用的开发者设计的开源数据库。它能支持广泛的使用场景，包括 web、移动端与后端应用。

这里回顾一下 SurrealDB 的一些[关键特性](https://github.com/surrealdb/surrealdb/?tab=readme-ov-file#what-is-surrealdb)：

- **实时协作。** SurrealDB 既可作为数据库使用，也可作为 API 后端服务使用。
- **多模态。** SurrealDB 支持从客户端设备发起 SQL 查询、GraphQL、ACID 事务、WebSocket 连接、结构化与非结构化数据、图查询、全文索引，以及地理空间查询。
- **细粒度访问控制。** SurrealDB 提供行级、基于权限的访问控制。

## SurrealDB 插件特性

安装 SurrealDB 数据源后，你会进入配置编辑器，看起来像这样：

%3Aquality(90)%2F&w=3840&q=75)

创建数据源很简单。首先，提供一个带凭证的 endpoint。然后，测试数据源是否可用，就完成了！

*注意：出于安全原因，我们建议只授予 Grafana 对你的数据的只读权限。*

%3Aquality(90)%2F&w=3840&q=75)

SurrealDB 插件目前发布时只包含最基础的能力。你可以用内置查询编辑器写 SurrealQL 查询，不过像 macro 这类 Grafana 功能暂时还不支持。但别担心 —— 我们计划后续加上像其他数据源那样提供的 Query Builder UI。

我们希望在接下来的几个月里，借助优秀社区的帮助尽可能扩展这个插件。这个 SurrealDB 数据源以**实验状态（experimental）**发布，主要目标是收集用户反馈、评估对该插件的兴趣。我们想了解它在社区中的实用性与受欢迎程度，以便判断继续开发的可行性与价值。

基于收到的反馈与兴趣程度，我们会分阶段演进这个插件：先是功能更丰富的 public preview，然后是 GA（general availability）发布。

在这个过程中，你的输入对我们极其宝贵，它将塑造 Grafana 中 SurrealDB 数据源的未来方向与增强内容。所以如果你有任何问题或建议，请随时[在 GitHub 上发起讨论](https://github.com/grafana/surrealdb-datasource/discussions)，或[在 GitHub 上提交 issue](https://github.com/grafana/surrealdb-datasource/issues) 报告 bug。

## 更多了解 SurrealDB 插件

如果你有兴趣了解更多，可以在 [GitHub](https://github.com/grafana/surrealdb-datasource/) 上查看代码与文档，并把它安装到你的预生产 Grafana 环境中试试手。由于它是实验性插件，我们非常期待听到你的反馈、功能请求与 PR！

从没用过 SurrealDB？没问题！SurrealDB 的人已经为你想好了。他们有[可下载的示例数据集](https://docs.surrealdb.com/docs/surrealql/demo/)，你可以在自己的 SurrealDB 实例里试用。

至于下一步，请持续关注[我们的 GitHub 讨论](https://github.com/grafana/surrealdb-datasource/discussions)与 [issue](https://github.com/grafana/surrealdb-datasource/issues) 获取最新更新。我们欢迎贡献，无论大小，无论是讨论还是代码本身！我们还计划在今年扩充数据源目录，敬请期待未来几个月的更多消息。

下图展示这个插件在数据路径上的位置，以及它目前的能力边界：

```
 ┌──────────────────────────┐
 │ SurrealDB 实例            │
 │  · SurrealQL             │
 │  · 行级权限（只读建议）    │
 └────────────┬─────────────┘
              │ endpoint + 凭证
              ▼
 ┌──────────────────────────┐
 │ Grafana SurrealDB 数据源  │
 │  （experimental）         │
 │  · 内置查询编辑器          │
 │  · 手写 SurrealQL        │
 │  ✗ macro 暂不支持         │
 │  ✗ 暂无 Query Builder UI │
 └────────────┬─────────────┘
              ▼
 ┌──────────────────────────┐
 │ Grafana 仪表盘 / Explore  │
 └──────────────────────────┘

 成熟度路径：experimental → public preview → GA
                      ▲
                取决于社区反馈与使用量
```

注意成熟度那一行：插件是否继续投入，直接取决于这个阶段收到的反馈量。

> 💡 **译注**：Grafana 对插件的成熟度分级值得记住 —— **experimental** 表示 API 与配置可能随时变动、不建议用于生产；**public preview** 表示功能基本完整、仍可能有破坏性变更；**GA** 才给出稳定性承诺。文中明确说这个插件处于 experimental，并直白地写了「主要目标是收集反馈、判断是否值得继续开发」，这在开源项目里是相对诚实的表态。另外，SurrealDB 的「多模态」指的是同一个数据库同时支持文档、图、关系、时序等模型，而不是通过多个独立引擎拼装。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- SurrealDB 在 GitHub 上有超过 24,000 个 star，是一个为构建现代应用的开发者设计的开源数据库
- %3Aquality(90)%2F&w=3840&q=75)
- 细粒度访问控制。 SurrealDB 提供行级、基于权限的访问控制

**行文脉络**

- SurrealDB 是什么？
- SurrealDB 插件特性
- 更多了解 SurrealDB 插件

*（本段由正文结构与核心要点自动整理。）*
