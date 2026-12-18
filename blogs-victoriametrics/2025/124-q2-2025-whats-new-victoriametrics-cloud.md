# MCP Server 集成与更多内容：VictoriaMetrics Cloud 2025 Q2 新特性

> 原文标题：MCP Server Integration & Much More: What's New in VictoriaMetrics Cloud Q2 2025
> 原文链接：https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/
> 发布日期：2025-07-02

---


## 核心要点

- 这个新类别上线时提供了 3 个面向常用 exporter 的强大集成
- 与此同时，对旧版 TLS 的支持——TLS 1.0 与 1.1——将在 3 个月后禁用
- 作为持续提升 VictoriaMetrics Cloud 安全性的一部分，我们现在已在所有负载均衡器上启用 TLS 1.3
- 确保它们支持 TLS 1.2 或 1.3
- TLS 1.0 和 1.1 的支持将在 2025 Q3 移除

## 导读

2025 Q2 又为 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/)带来了一波改进！如果你收看了我们最新的[季度线上聚会](https://www.youtube.com/watch?v=Sm01vl0_Ew4)，你会亲眼看到我们如何让可观测性变得更易用、更强大、更具交互性。（全文分 8 个小节展开。）

---

本季度的亮点包括增强的 **Access Token 多租户支持**，以及通过 **MCP Server** 集成和 **code-first 库**与 VictoriaMetrics Cloud 交互的令人兴奋的新方式。新的**告警与 recording rule 集成**，以及通过**理解你真正在用哪些 metrics 来提升节省**的新颖独特方式，也是这个出色团队持续投入的方向。我们还在继续改进文档，用全新的方式[发现与部署集成](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/)。

别忘了今天就[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)免费试用所有这些功能。

留到最后——本文结尾我们会预告今年正在酝酿的一件大事。提示：它可能会改变你对日志解决方案在性能、可扩展性和互操作性方面的看法。

我们详细看看都有哪些新东西。

## 借助 Access Token 增强的多租户支持

企业级可观测性的一个关键需求是**多租户（multi-tenancy）**——严格隔离不同用户或群体的数据，不让它们相互干扰或跨边界可见。在很多可观测性平台里，这是一件棘手且容易出错的事。

在 [VictoriaMetrics Cloud](https://console.victoriametrics.cloud/)，我们通过为 **Cluster Deployment 引入租户专属 Access Token（Tenant-Specific Access Tokens）** 让这件事变得简单又安全。你现在可以直接在 UI 中、只需几次点击，就能生成绑定到特定 tenant 的专用 token。然后用这些 token，通过同样熟悉的 URL 端点发送或读取数据——只是范围被限定在该 tenant 的数据上。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/create-new-token.webp)创建租户专属 token

为了让管理员的管理更轻松，我们为 Access Token 增加了 **「Last Used at」** 信息。这帮助你审计一段时间内的访问情况、识别陈旧或未使用的 token，并安全地清理旧 token。它也适合检查是否有用户过度使用了他们的凭据。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/token-last-used.webp)Access Token 最后使用信息

我们还在 **Monitoring** 区域下新增了 **Access Token Usage Monitoring 图表**。它提供实时视图，展示每个 token 正在处理多少并发请求。这是了解跨租户使用模式并快速定位问题的强大方式。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/token-monitoring.webp)Access Token 并发使用图表

想上手？关于如何创建和管理 Access Token 的完整文档在[这里](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/access-tokens/)。

## 与 Cloud 对话！MCP Server 集成

正如 [Alexander Marshalov 在演讲中分享的](https://www.youtube.com/watch?v=1k7xgbRi1k0)，全新的 **VictoriaMetrics MCP Server** 来了——它会改变游戏规则。有了它，你现在可以用**自然语言**与 metrics 交互，让可观测性更易用，不必为所有事情都建 dashboard。

现在，我们更进一步，把这项能力直接集成进 VictoriaMetrics Cloud，归入一个新的集成类别：**AI Assistants**。

与任何其他集成一样，你只需要一个 **Access Token** 和你的 **deployment URL**，就能开始就 metrics 提问。无论你用 Claude Desktop、Cursor、Visual Studio Code，还是其他支持 AI 插件的助手——你离对话式可观测性只差几次点击。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/mcp-integration.webp)VictoriaMetrics Cloud UI 中的引导式集成

想深入了解？前往 [VictoriaMetrics Community MCP 仓库](https://github.com/VictoriaMetrics-Community/mcp-victoriametrics)，在本地或云端安装 MCP server，马上开始与你的 metrics 对话。

之后你就准备好了，可以询问应用 metrics 的情况——例如成功率和延迟——瞬间就能拿回洞察。没有复杂查询，无需猜测——直接给答案。

> 💡 **译注**：MCP（Model Context Protocol）是 Anthropic 提出的开放协议，用来把外部数据源与工具暴露给 LLM 客户端（Claude Desktop、Cursor、VS Code 等）。VictoriaMetrics MCP Server 实际上是把 VictoriaMetrics 的 HTTP API 包装成一组 MCP tool，模型据此自行决定调用 `/api/v1/query`、`/api/v1/series`、`/api/v1/status/tsdb` 等端点，因此「用自然语言查 metrics」的本质是**模型生成 MetricsQL 并调用只读 API**。

下图示意 MCP 的调用链路：

```
  ┌──────────────────┐   MCP 协议    ┌────────────────────┐   HTTP API   ┌──────────────┐
  │ AI 助手（客户端）│──────────────▶│ VictoriaMetrics    │─────────────▶│ VictoriaMetrics │
  │ Claude Desktop   │   tool call   │ MCP Server         │  只读查询     │ Cloud / 实例 │
  │ Cursor / VS Code │◀──────────────│ (自然语言 → 查询)  │◀─────────────│              │
  └──────────────────┘   结果/图表    └────────────────────┘   metrics    └──────────────┘
          │                                     │
          │  用户提问："近一小时错误率如何？"     │  仅暴露只读 API
          └─────────────────────────────────────┘
```

MCP Server 支持 VictoriaMetrics 中几乎**所有只读 API**——基本上你在 VMUI 里能做的事都可以（只是现在可以通过自然语言完成）：

- 查询 metrics 并探索数据（如果你的助手支持，还能画图）
- 列出并导出可用的 metrics、labels、label values 以及完整的 time series
- 分析、解释并追踪你的查询
- 调试 relabeling 规则、downsampling 设置和 retention 配置
- 检查告警与 recording rule，看看哪些正在触发
- 获取 metric 使用统计并探索 cardinality
- 检查你的实例配置与使用元数据

别错过成为老 Abe 的机会。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/ai-meme.webp)

不想自己部署 MCP server？

你可以把自己的 agent 指向 `https://play-mcp.victoriametrics.com/mcp`。这个 URL 是给 agent 用的，不是给你浏览器用的！

## 用代码操作 Cloud！新的 Go 库

但并非一切都是关于 AI 和问 agent。有时我们也需要 ~~vibe~~ 写代码！或者至少试一试。
这就是为什么我们让构建、自动化和集成 VictoriaMetrics Cloud 变得更简单。这一次直接来自你的 Go 代码。

我们要介绍 [`victoriametrics-cloud-api-go`](https://github.com/VictoriaMetrics/victoriametrics-cloud-api-go)，一个全新的 VictoriaMetrics Cloud API 官方 Go 客户端。这个库提供了与你的 deployment 交互的强类型接口，让以编程方式管理监控基础设施变得简单。

无论你是在为 CI/CD 流水线编写设置脚本、自动化创建 deployment，还是管理 access token，这个库都旨在帮你以最小投入**用代码操作 cloud**。

### 你能用它做什么？

这个 Go 库为所有关键的 VictoriaMetrics Cloud API 端点提供一等支持，包括：

- **Deployments**：列出、创建、更新、删除并获取你的 cluster deployment 配置
- **Access Tokens**：创建、撤销并检查 token（含最后使用元数据）
- **Cloud Info**：发现可用的云服务商、区域、实例类型和 VM 版本
- **Account Info**：获取当前账户与订阅的详情

所有 API 交互都是完全强类型的，并在底层处理 HTTP 细节，因此你可以专注于业务逻辑——而不是解析 JSON。

在[这里](https://console.victoriametrics.cloud/api-docs)查看 API 文档！

如果你想知道它长什么样，[README](https://github.com/VictoriaMetrics/victoriametrics-cloud-api-go)已经提供了许多示例，帮你快速上手。

## 新集成类别：告警与 Recording Rules

AI 和代码自动化先说到这里！我们也来用用 UI，好吗？

如果你错过了，在[最近的博文](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/)中我们谈到了集成，以及我们多么重视互操作性的力量、以及让用户省心这件事。

今天我们宣布为 VictoriaMetrics Cloud 增加一种全新的**集成类型**：**告警与 Recording Rules**！

这个新类别上线时提供了 3 个面向常用 exporter 的强大集成：

- **Node Exporter**
- **Kube State Metrics**
- **cAdvisor**

这些集成由优秀的开源项目 [Awesome Prometheus Alerts](https://samber.github.io/awesome-prometheus-alerts/) 提供支持。现在，不必再手动复制和调整 Prometheus rule YAML 文件，你可以直接从 console 中、只需几次点击，就从精选列表中**挑选你偏好的规则和告警**。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/rules-integration.webp)新集成：告警与 Recording rules

监控中最大的挑战之一是知道**该配置哪些告警**、它们长什么样，以及出问题时它们是否真的有用。告警疲劳是真切存在的——这个集成帮助解决这个问题。

有了这次更新，你现在可以：

- 浏览流行且久经考验的告警规则
- 以可视化方式预览规则定义与阈值
- 立即把它们部署到你的 VictoriaMetrics Cloud 环境

这减少了认知负担，让用户能**从真正重要的告警开始**——不用再写 YAML。

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/rules-integration-2.webp)从目录中选择告警

## 追踪 metrics 使用情况：了解你真正需要什么

我们在 [Explore](https://docs.victoriametrics.com/victoriametrics-cloud/exploring-data/) 区域的 **Cardinality Explorer** 中新增了一个强大功能：**Track ingested metrics usage**。该工具由 [VMUI](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui) 提供支持，让你看清自己的 metrics 实际被查询的频率。

这基于 VictoriaMetrics 内置的独特 [metric name usage tracker](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#track-ingested-metrics-usage) 功能——现在它**对所有 Cloud 用户默认启用**。

现在你会看到每个 metric name 的两个关键字段：

- **Requests Count** – 涉及该 metric 的查询总数
- **Last Request** – 最近一次使用的时间戳

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/unused-queries.webp)Explore 标签页中的 metric 使用统计

这类洞察非常有价值。在很多可观测性平台中，未使用的 metrics 会悄悄累积——浪费资源、抬高成本。有了 VictoriaMetrics，你现在可以**识别出低使用率或未使用的 metrics**，并放心地采取行动。

敬请期待——我们正在准备一篇专门的博文，通过真实案例演示如何用这个功能优化配置并降低成本。

知道什么被使用（什么没被使用）之后，你就能清理陈旧数据、调整 dashboard，并降低存储开销。

## 重要更新：TLS 版本支持变更

作为持续提升 VictoriaMetrics Cloud 安全性的一部分，我们现在已在所有负载均衡器上启用 **TLS 1.3**。

与此同时，对旧版 TLS 的支持——**TLS 1.0** 与 **1.1**——将**在 3 个月后禁用**。移除对这些版本的支持有助于我们为所有用户确保更强的默认安全基线。

我们强烈建议检查你的客户端、库或 exporter，确保它们支持 **TLS 1.2 或 1.3**。大多数现代工具已经支持，所以对很多人来说这会是平滑升级——但现在正是复查的好时机！

TLS 1.0 和 1.1 的支持将在 **2025 Q3** 移除。

请按需升级，以继续安全地访问 VictoriaMetrics Cloud。

这一变更同时提升了性能和加密质量，让你的 metrics 在传输中更安全。

## 文档改进

正如我们刚提到的，本季度我们也在大力改进文档。你可以在[最新博文](https://victoriametrics.com/blog/integrations-made-easy-with-victoriametrics-cloud/)中了解新的集成文档思路。

除此之外，欢迎看看这些全新的章节：

- [Exploring data](https://docs.victoriametrics.com/victoriametrics-cloud/exploring-data/)，由 [VMUI](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/#vmui) 和 [MetricsQL](https://docs.victoriametrics.com/victoriametrics/metricsql/) 驱动
- [Tiers and deployments types](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/tiers-and-types/)，回答了历史上仅次于「生命的意义」的第二大问题：*Single 还是 Cluster？*
- 当然还有 [Integrations](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/)

## 接下来是什么？

幕后有很多事情在进行——其中一部分已经进入产品了！

### VictoriaMetrics Cloud 中的 VictoriaLogs

我们的 **VictoriaLogs 集成**进展很快，已经在 Cloud console 中直接推出支持。如果你还没试过，看看[这里的 playground](https://play-vmlogs.victoriametrics.com/select/vmui)。

我们的 staging 环境里已经可用的功能：

- 用于创建和管理 **VictoriaLogs deployment** 的 UI 支持
- 用于自动化日志 deployment 生命周期的 **API**
- **VLUI 集成**与日志
- **Access Token**，方便地发送和读取数据

如你所见，我们一天天接近目标！但我们需要你的帮助。
我们正基于真实用户需求来塑造它——所以如果你想帮我们覆盖更多使用场景，请花一分钟填写我们的简短问卷：

- <https://forms.gle/aXMTEijVQgiEVPqu5>

你的反馈非常重要！

![](https://victoriametrics.com/blog/q2-2025-whats-new-victoriametrics-cloud/vlogs.webp)VictoriaMetrics Cloud staging 中的 VictoriaLogs

### 新区域：新加坡

我们正在扩展全球布局！**新加坡**的全新区域即将上线。敬请期待——它将在**接下来几周内 Generally Available**，让 VictoriaMetrics Cloud 离亚洲用户更近。

### ……更远的未来

我们不会止步于 metrics 和 logs。VictoriaLogs 进展顺利，我们同时也在为**分布式追踪**支持打基础。看看：

- [GitHub Issue #8148](https://github.com/VictoriaMetrics/VictoriaMetrics/issues/8148)
- [Dev Note: Distributed Tracing with VictoriaLogs](https://victoriametrics.com/blog/dev-note-distributed-tracing-with-victorialogs/)

这是迈向**完整可观测性套件**并原生集成到 VictoriaMetrics Cloud 的巨大一步。我们迫不及待想向你展示接下来的东西！

感谢阅读，也感谢你成为 VictoriaMetrics 社区的一员。一如既往，你的意见帮助塑造我们产品的未来。

想亲自体验最新改进？[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp)，今天就来试试！

---

## 总结

**关键结论**

- 这个新类别上线时提供了 3 个面向常用 exporter 的强大集成
- 与此同时，对旧版 TLS 的支持——TLS 1.0 与 1.1——将在 3 个月后禁用
- 作为持续提升 VictoriaMetrics Cloud 安全性的一部分，我们现在已在所有负载均衡器上启用 TLS 1.3

**行文脉络**

- 借助 Access Token 增强的多租户支持
- 与 Cloud 对话！MCP Server 集成
- 用代码操作 Cloud！新的 Go 库
- 新集成类别：告警与 Recording Rules
- 追踪 metrics 使用情况：了解你真正需要什么
- 重要更新：TLS 版本支持变更
- 文档改进
- 接下来是什么？

*（本段由正文结构与核心要点自动整理。）*
