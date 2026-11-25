# Grafana Tempo 2.9 发布：支持 MCP server、TraceQL metrics 采样以及更多

> 原文标题：Grafana Tempo 2.9 release: MCP server support, TraceQL metrics sampling, and more
> 原文链接：https://grafana.com/blog/grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more/
> 发布日期：2025-10-22

---


## 核心要点

- 例如 sample=0.01 会检查 1% 的数据
- 当我们不加 query hint 时，总请求时间是 7.35 秒；加上 query hint 时，总请求时间是 2.89 秒
- 分桶包括 300ms（5min）、1800s（30min）与 3600s（1hr）
- Grafana Tempo 2.9 现已可用，带来 MCP server 支持、TraceQL 性能改进，以及更多
- 现在，随着 Tempo 2.9 的发布，我们很高兴把这个能力也扩展到开源社区

## 导读

[Grafana Tempo 2.9](https://github.com/grafana/tempo/releases/tag/v2.9.0) 现已可用，带来 MCP server 支持、TraceQL 性能改进，以及更多。（全文分 4 个小节展开。）

---

看下面的视频，可以看到 Tempo MCP server 的实际运作，并了解如何加速 TraceQL metrics 查询；或者继续读下去，快速了解这些更新以及其他更新。[Grafana Tempo 2.9 release notes](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt) 与 [changelog](https://github.com/grafana/tempo/releases/tag/v2.9.0) 提供了更深入的细节，并包含本次发布带来的所有变更。

（视频：https://www.youtube.com/watch?v=dUQQwOsIAP4）

## 用 LLM 分析 tracing 数据：MCP server 支持

[Model Context Protocol (MCP)](https://modelcontextprotocol.io/) 是由 Anthropic 开发的开源标准，它定义了 LLM 与 AI 助手（比如 [Claude Code](https://www.anthropic.com/claude-code) 或 [Cursor](https://cursor.com/en)）如何以一致的方式安全连接到外部数据源。

几个月前，我们[分享过](https://grafana.com/blog/2025/08/13/llm-powered-insights-into-your-tracing-data-introducing-mcp-support-in-grafana-cloud-traces/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text) Grafana Cloud Traces——由 Tempo 驱动的全托管分布式追踪系统——已经包含 MCP server 支持。现在，随着 Tempo 2.9 的发布，我们很高兴把这个能力也扩展到开源社区。

Tempo 2.9 [现在包含一个 MCP server](https://github.com/grafana/tempo/pull/5212)，它通过 TraceQL 查询与其他端点直接访问你的分布式追踪数据。这意味着你现在可以利用 LLM 与其他 agent，更轻松地理解服务之间的交互，并更快地调查和诊断问题。

例如，你可以让 Claude 列出 Tempo 里所有的服务。

![一个终端窗口，展示 Tempo 中服务列表的 MCP server 返回结果](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F958x592%2F4b4f290569%2Ftempo-mcp-server-support.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

Tempo 中的 MCP server 支持是一个实验性特性。想了解 MCP 的更多信息，以及 Tempo MCP server 的示例和上手方式，请参考 [MCP 文档](https://modelcontextprotocol.io/docs/getting-started/intro)、[Tempo release notes](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt#access-tracing-data-with-the-tempo-mcp-server)，以及 [6 月](https://youtu.be/RIK0OY0QW9o?si=5TksgtY0thLxQduf&t=500)和 [8 月](https://www.youtube.com/live/88PqxxiqASg?si=nLHorYbmQGnGUqQ7&t=136)的 Tempo 社区会议。

> 💡 **译注**：**MCP 在这里扮演的角色，比"让 AI 能查数据"要重要得多，值得说清它的机制**。**在没有 MCP 之前，让 LLM 查 Tempo 的做法是**：**你把 TeraQL 查询写在 prompt 里，把结果粘贴回去，或者自己写个脚本调用 API**。**问题在于**：**LLM 不知道你的 Tempo 里有哪些服务、有哪些 span 属性、有什么时间范围的数据**——**它必须先"看见"数据源的结构，才能构造有意义的查询**。**MCP 的本质是**把"能力"而不是"数据"暴露给 LLM**：**server 会声明一组 tool（比如 `list_services`、`search_traces`、`query_metrics`），每个 tool 带参数 schema；LLM 通过几次 tool 调用逐步缩小范围，而不是一次性猜一个查询**。**这就是为什么文章举的例子是"让 Claude 列出所有服务"**——**这是最朴素但最关键的一步**：**先发现有什么，再决定查什么**。**一个很实际的差别**：**没有 MCP 时，你问"为什么支付服务慢了"，LLM 只能给你通用建议（"检查数据库连接池"）；有 MCP 时，它会先 `list_services` 找到 `payment-svc`，再按该服务的 `resource.service.name` 查最近一小时最慢的 span，然后定位到具体操作**。**顺带说，把 MCP server 放进 Tempo 本体（而不是只放在 Grafana Cloud 里）这件事本身就值得注意**：**它意味着 OSS 用户拿到的是同一个能力，而不是云版本的专属功能**——**这和 Tempo 一贯的"cloud-first 但最终回馈 OSS"的路线一致**。**另外提醒一点**：**文章明确标注这是 experimental 特性**——**MCP 在 2025 年仍然快速演进（协议本身在改），所以 tool 的返回格式、鉴权方式都可能在下一个版本变**。**生产环境接入前，建议把它当成"辅助排查"而不是"自动化决策"的通道**。

## 加速查询：TraceQL metrics 采样

如果你读过我们的 [Tempo 2.8 发布博客](https://grafana.com/blog/2025/06/12/grafana-tempo-2.8-release-memory-improvements-new-traceql-features-and-more/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)，你可能已经熟悉 TraceQL query hints——这是[你可以加到 TraceQL 查询里](https://grafana.com/docs/tempo/latest/traceql/construct-traceql-queries/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text#retrieve-most-recent)的特殊选项，用来改变 Tempo 处理请求的方式。在 2.9 版本中，我们[又加了几个 query hint](https://github.com/grafana/tempo/pull/5469)，这次是让你通过概率采样返回近似结果，从而加速查询。这在数据量大或保留期长的环境里特别有用。

采样能加速查询，但代价是准确性：它返回的是近似值，可能偏离精确的 metric，因为 Tempo 只查看了一部分 span 来外推结果。

Tempo 2.9 引入的核心 query hint 包括：

- `with(sample=true)`
- `with(sample=0.xx)`

`with(sample=true)` 启用动态采样，是我们推荐使用的方式。如果你需要对采样行为有更多控制，`with(sample=0.xx)` 启用固定的概率采样。例如 `sample=0.01` 会检查 1% 的数据。如果你需要比这更多的控制，请看[文档](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/sampling-guide/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)。

我们可以运行下面两条查询，看看它们如何对比，并通过查看各自查询的 query inspector 来看它们耗时多久。

```traceql
{ } | rate()
{ } | rate() with (sample=true)
```

绿线代表查询 A，黄线是带采样的查询 B。可以看到它们看起来相当相似，但运行耗时上有明显差别。当我们不加 query hint 时，总请求时间是 **7.35 秒**；加上 query hint 时，总请求时间是 **2.89 秒**。

*注：如果你在加上 query hint 后没看到多少时间差异，那可能是你的查询结果已经被缓存了。*

![一张 Tempo 图表截图，显示一条波动的黄线标注为「rate」……](https://grafana.com/mw/_next/image/?url=https%3A%2F%2Fa-us.storyblok.com%2Ff%2F1022730%2F1105x867%2F7ecd27610e%2Ftraceql-metrics-sampling-2.png%2Fm%2Ffilters%3Aformat(webp)%3Aquality(90)%2F&w=3840&q=75)

想了解 metrics 采样的更多信息，请看[文档](https://grafana.com/docs/tempo/latest/metrics-from-traces/metrics-queries/sampling-guide/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)、[PR](https://github.com/grafana/tempo/pull/5469)、[release notes](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt#traceql-metrics-sampling) 以及 [8 月社区会议](https://www.youtube.com/live/88PqxxiqASg?si=rLQg7WDyb7XHjZSt&t=2417)。也请告诉我们你对这个特性的看法，以便我们在需要时做改进！

下图示意 TraceQL metrics 采样的工作方式与代价：

```
   查询：{ } | rate()  [时间范围 6h，约 12 亿 span]

   ┌──────────────────────────────────────────────────────────────┐
   │  不加 hint（精确）                                             │
   │  ┌──────────────────────────────────────────────────┐        │
   │  │ 扫描全部 span ████████████████████████████████    │        │
   │  │ 100%                                             │        │
   │  └──────────────────────────────────────────────────┘        │
   │  耗时 7.35s     结果：精确                                     │
   │                                                              │
   │  加 hint（with(sample=true) 动态采样）                          │
   │  ┌──────────────────────────────────────────────────┐        │
   │  │ 扫描抽样 span ███░░░░░░░░░███░░░░░░░░███░░░░░░░    │        │
   │  │ 约 1/N，N 由 Tempo 按数据量自适应                      │        │
   │  └──────────────────────────────────────────────────┘        │
   │  耗时 2.89s     结果：近似（外推）                              │
   └──────────────────────────────────────────────────────────────┘

   with(sample=0.01) → 固定只看 1% 的数据（想精确控制比例时用）
```

**关键取舍**：**近似值在"看趋势"时完全够用（曲线的形状一致），但在"做容量规划或计费"时不行**——**采样误差在大盘上会体现为百分之几的偏差**。

## 多租户环境的运维改进

Tempo 2.9 包含若干运维改进，特别是针对运行多租户环境的人。这些改进让"每个租户的 traces 表现如何、问题可能在哪里"更容易看清，形成反馈闭环来帮助改进 tracing 管道。

下面我们重点介绍其中两项，完整清单请参考 Tempo [changelog](https://github.com/grafana/tempo/releases/tag/v2.9.0) 与 [release notes](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt)。

### 监控查询 I/O 与 span 时间戳距离的新 metrics

一个[新的](https://github.com/grafana/tempo/pull/5310) `query_frontend_bytes_inspected_total` [counter](https://prometheus.io/docs/concepts/metric_types/#counter) 显示从磁盘与对象存储读取的总字节数。它为 I/O 操作提供可见性，用于监控查询性能。

我们还[新增](https://github.com/grafana/tempo/pull/4936)了两个 [histogram](https://prometheus.io/docs/concepts/metric_types/#histogram)：一个统计结束时间戳在未来的 span 数量，一个统计结束时间戳在过去的 span 数量：

- `spans_distance_in_future_seconds`
- `spans_distance_in_past_seconds`

分桶包括 300ms（5min）、1800s（30min）与 3600s（1hr）。

`spans_distance_in_future_seconds` 的值应该为零。如果不是，说明存在无效的 span。这些 span 可能无法通过 search API 找到，所以这个 metric 对发现问题特别有用，比如暴露时钟偏移（clock skew）以及偏移有多严重。

更多信息和示例，请看我们的[文档](https://grafana.com/docs/tempo/latest/operations/monitor/query-io-and-timestamp-distance/?pg=blog&plcmt=body-txt)。

### cost-attribution usage tracker 支持 scope

在 cost-attribution usage tracker 的维度里，你现在可以用 `resource <attribute>` 只按 resource 级属性来限定范围，用 `span.<attribute>` 只按 span 级属性来限定。

以前只有 `<attribute>`，会同时看 resource 与 span 两级，但若两级都存在，这可能导致 resource 级属性被覆盖。想看实际使用的例子，访问 [Usage tracker 文档](https://grafana.com/docs/tempo/latest/configuration/usage-tracker/?pg=blog&plcmt=body-txt#scope-dimensions-by-resource-or-span)。你也可以看 [PR](https://github.com/grafana/tempo/pull/5646) 里的基准数据。

## 如何了解更多——以及 Grafana Tempo 的下一步

要看 Tempo 2.9 中 TraceQL 性能改进、bug 修复与破坏性变更的完整列表，请参考 [changelog](https://github.com/grafana/tempo/releases/tag/v2.9.0) 与 [release notes](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt)。

往前看，我们正在[开发一个新的、实验性的 vParquet5](https://github.com/grafana/tempo/issues/4694) block 格式。我们已经合并了一个[PR](https://github.com/grafana/tempo/pull/5495)，用于提升 TraceQL metrics 性能的低分辨率时间戳列；还有一个[PR](https://github.com/grafana/tempo/pull/5639)，用于整数值的专用列。我们也预计会有即将到来的破坏性变更。想更多了解 Parquet block 格式，看我们的[文档](https://grafana.com/docs/tempo/latest/configuration/parquet/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)。想稍微多了解一些变更，请看[8 月社区会议](https://www.youtube.com/live/88PqxxiqASg?si=VwfjGPkDuxrC19dA&t=2117)。

我们还在开发一个新的 Tempo 架构，代号 [Project Rhythm](https://grafana.com/docs/tempo/latest/release-notes/v2-9/?pg=blog&plcmt=body-txt#project-rhythm-new-tempo-architecture)，目前是实验性的。该项目旨在去掉 replication factor 3（RF3）的要求，解耦读写路径以获得更好的可扩展性与可靠性，并为更低的总拥有成本和未来增长奠定基础。

如果你有兴趣听更多 Grafana Tempo 新闻或搜索进展，请在 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text) 的 #tempo 频道加入我们，在[我们的社区论坛](https://community.grafana.com/c/grafana-tempo/40?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)提问，在 [X（原 Twitter）](https://twitter.com/actually_chores)上联系，或者参加我们[每月的 Tempo 社区会议](https://docs.google.com/document/d/1yGsI6ywU-PxZBjmq3p3vAXr9g5yBXSDk4NU8LGo8qeY/edit#)。到时候见！

如果你想更靠近"魔法发生的地方"，为什么不看看我们在 Grafana Labs 的[开放职位](https://grafana.com/about/careers/?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more&plcmt=in-text)？

上手 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=in-text) 最简单的方式是通过 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=in-text)，我们的永久免费套餐现在包含 50GB traces、50GB logs 与 10K 序列 metrics。[今天就免费注册！](https://grafana.com/signup/cloud/connect-account?pg=blog&plcmt=in-text)

**Tags**：[Tempo](https://grafana.com/tags/tempo?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more) · [Tracing](https://grafana.com/tags/tracing?pg=grafana-tempo-2-9-release-mcp-server-support-traceql-metrics-sampling-and-more)

> 💡 **译注**：**`spans_distance_in_future_seconds` 这个 metric 背后是一个 tracer 里非常典型、也非常隐蔽的 bug 类别，值得说明它为什么值得单独做一个 metric**。**一个 span 的结束时间戳在"未来"，意味着这个 span 声称它比现在更晚结束**。**这在逻辑上不可能，所以它必然来自**客户端时钟不准**或**计算错误**。**为什么这个问题严重**？**因为 Tempo（以及几乎所有 trace 后端）是用时间范围来切分和检索数据的**——**如果一个 span 的时间戳偏到了未来的某个时间点，它就会被写进错误的 block（时间分片）**。**后果是**：**你在正确的时间范围内查不到它（它躺在未来某个 block 里），而在未来那个时间点查又找不到其他相关 span（因为那些 span 在正确的位置）**——**这条 trace 就"断"了**。**这就是文章说"这些 span 可能无法通过 search API 找到"的含义**。**更隐蔽的一层是**：**时钟偏移不仅影响检索，还会影响 trace 的父子关系重建**——**如果子 span 的开始时间早于父 span，UI 上的瀑布图会显示得很奇怪（负的耗时）**。**为什么用 histogram 而不是 counter**？**因为你需要知道"偏移有多严重"**——**偏移 200ms 是无害的（NTP 抖动范围内），偏移 2 小时说明这台机器的时钟是错的**。**分桶设在 300ms / 1800s / 3600s 很有讲究**：**300ms 桶是"正常抖动"的上界**（**大多数云环境的 NTP 偏差在几十毫秒**），**1800s 和 3600s 是"明显错误"**（**说明容器里的时钟停了、或者 VM 被挂起过**）。**实操建议**：**在 Tempo 所在环境里给这个 metric 加告警，阈值设在"1800s 桶出现任何非零值"**——**这能提前发现一类"追踪数据莫名缺失"的疑难问题**，**而这类问题在事后排查时几乎无法定位**。

> 💡 **译注**：**"Project Rhythm 要去掉 RF3 要求"这一句，其实是整篇发布说明里最有技术分量的部分，值得展开**。**RF3（replication factor 3）是指**每份 trace 数据写三份副本**——**这是 Tempo 的默认配置，因为它的存储后端（对象存储）本身已经有冗余，但 Tempo 的 ingester 需要保证在组件故障时不丢数据**。**三副本的代价很直接**：**写放大 3 倍（网络与对象存储 PUT 成本），存储成本 3 倍**——**对 traces 这种"数据量巨大、但查询频率远低于 metrics"的信号，这个成本尤其痛**。**为什么不能直接降到 RF1**？**因为 Tempo 的写入路径是**：**distributor 把 span 分发给多个 ingester，ingester 在内存里构建 block，攒够后 flush 到对象存储**。**如果只写一份，某个 ingester 挂了，它内存里未 flush 的 block 就丢了**。**Project Rhythm 的思路是**解耦读写路径**——**这通常意味着引入一个持久化的 WAL 或者中间队列（类似 Kafka），让"数据落地"和"数据组织成 block"变成两个独立的阶段**。**这样一来，ingester 崩溃不再意味着数据丢失（数据已经在队列里），于是 RF 可以降低**。**这也是为什么文章说它同时带来"更好的可扩展性与可靠性"**——**读写解耦后，你可以独立扩展摄入能力（加 consumer）和查询能力（加 querier），而不用一起扩**。**顺带说，这个思路和 Loki 的演进几乎一样**（**Loki 从"ingester + 复制"到"Kafka + 独立 consumer"也是同一动机**），**也和 Tempo 自己 2.8 版本的"内存改进"一脉相承**（**见 2.8 发布博客**）。**一个实用判断**：**如果你在自建 Tempo 且成本主要来自对象存储，Project Rhythm 是值得跟踪的项目；但它是 experimental，且涉及架构级变更，短期内不要上生产**。

> 💡 **译注**：**cost-attribution usage tracker 那个 `resource.` / `span.` 前缀的修复，看似只是个小的命名改动，但它是**多租户计费系统里一个经典陷阱**的实例，值得记一下**。**问题在于**：**OTel 的数据模型里，属性可以挂在两个层级上——resource 级（整台主机、整个服务的公共属性，如 `service.name`、`k8s.namespace.name`）和 span 级（单次调用的属性，如 `http.status_code`）**。**旧的 usage tracker 用 `<attribute>` 同时匹配两级，如果同名属性在两级都存在，就会**互相覆盖**——**而"覆盖"的方向取决于遍历顺序，于是同一份数据在不同时间可能算出不同的归属**。**这对计费是灾难性的**：**账单不可复现，客户投诉时无法自证**。**修复方式（加前缀显式区分）看起来平淡，但它反映了一个重要原则**：**任何用于计费/归属的维度，必须能从数据本身唯一确定，不能依赖"约定俗成"**。**顺带说，这也是 OTel 语义约定（SemConv）反复强调"属性应该挂在正确的层级"的原因**——**如果你把 `service.name` 打在 span 上而不是 resource 上，不仅会让 Tempo 的计费出错，还会让每条 span 都多存一份重复字符串（存储成本）**。**一个实用检查**：**如果你在自建 Tempo 并做成本归属，先跑一次 `{ } | by(resource.service.name) | count() over 1h` 之类的查询，确认属性确实在 resource 层**——**搭错层级的属性，后期迁移成本很高**。

---

## 总结

**关键结论**

- 例如 sample=0.01 会检查 1% 的数据
- 当我们不加 query hint 时，总请求时间是 7.35 秒；加上 query hint 时，总请求时间是 2.89 秒
- 分桶包括 300ms（5min）、1800s（30min）与 3600s（1hr）

**行文脉络**

- 用 LLM 分析 tracing 数据：MCP server 支持
- 加速查询：TraceQL metrics 采样
- 多租户环境的运维改进
- 如何了解更多——以及 Grafana Tempo 的下一步

*（本段由正文结构与核心要点自动整理。）*
