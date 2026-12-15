# ClickHouse 收购 HyperDX：开源可观测性的未来

> 原文标题：ClickHouse acquires HyperDX: The future of open-source observability
> 原文链接：https://clickhouse.com/blog/clickhouse-acquires-hyperdx-the-future-of-open-source-observability
> 发布日期：2025-03-06

---

## 核心要点

- ClickHouse 收购了 HyperDX——一个完全开源、直接建在 ClickHouse 之上的可观测性平台，补齐了 ClickHouse 在 UI、告警与会话回放上的缺口。
- ClickHouse 的存储效率带来相比传统方案 **10 倍**的成本节省，而自家可观测团队用 ClickHouse 搭的 LogHouse 相比 Datadog 实现了 **200 倍**的成本下降。
- HyperDX 于 2024 年底开源 V2 UI，其四项主张与 ClickHouse 一致：基于标准的数据采集、开源优先、灵活的数据访问、极快的性能。
- 双方都以 OpenTelemetry 为采集标准，ClickHouse 目前还维护着 ClickHouse OpenTelemetry exporter。
- HyperDX Cloud 继续服务并接纳新客户，开源项目继续维护；Grafana 仍被定位为最好的跨数据源可观测性 UI。

## 导读

这是一篇收购公告，回答的问题是：ClickHouse 已经是很多可观测性平台（eBay、Netflix、Sentry、Instana）的底层存储，为什么还要自己买一个有 UI 的产品。文章给出的答案是「数据库本身不等于可观测性方案」——工程师还需要开箱可用的采集、可视化、告警和会话回放，而此前 ClickHouse 只能靠 OpenTelemetry 采集加 Grafana 展示拼出来。读完可以了解到这次收购补的是哪一段链路、HyperDX 的技术定位，以及现有用户会受到什么影响。

---

![HyperDX 与 ClickHouse](https://clickhouse.com/uploads/hyperdx_clickhouse_b85f02ef3e.png)

我们非常高兴地宣布，ClickHouse 已经收购了 [HyperDX](https://www.hyperdx.io/)——一个完全开源、构建在 ClickHouse 之上的可观测性平台。这一举措强化了我们向全球开发者和企业交付最快、最具成本效益、最可扩展的可观测性平台的承诺。把 HyperDX 强大的 UI 与会话回放能力，和 ClickHouse 业界领先的数据库性能结合起来，我们将把开源可观测性推进到下一个层次。

## 可观测性本质上是一个数据问题

[可观测性](https://clickhouse.com/resources/engineering/what-is-observability) 从根本上是一个数据问题。数据集的规模，直接决定构建一个可观测性平台有多难、有多贵。这也是为什么在创办一家可观测性公司、或在内部自建可观测性平台时，数据库选型是最重要的决策之一。

这也正是 ClickHouse 多年来一直是可观测性平台骨干的原因：它为 [eBay](https://clickhouse.com/videos/monitorama-pdx-2024-distributed-tracing-all-the-warning-signs-were-out-there) 和 [Netflix](https://www.youtube.com/watch?v=HRh5setqGCU) 这类公司的日志、指标、追踪方案提供动力，也为 [Sentry](https://sentry.engineering/blog/introducing-snuba-sentrys-new-search-infrastructure) 和 [Instana](https://clickhouse.com/blog/ibm-instance-monitoring-clickhouse-performance) 这类可观测性创业公司提供动力。ClickHouse 颠覆性的存储效率几乎把成本曲线压平了——相比传统方案节省 **10 倍**；而极快的查询性能则保证工程师排查生产问题时不用干等慢工具。我们最早在 [《The State of SQL-Based Observability》](https://clickhouse.com/blog/the-state-of-sql-based-observability) 一文中讨论过这个趋势，此后在与客户和伙伴的交流中，它持续升温。

然而，光有一个数据库并不构成可观测性方案。工程师需要开箱即用的数据接入与可视化、告警，以及其它「装上就能跑」的 DevOps 工具。在此之前，ClickHouse 依赖 [OpenTelemetry 采集数据](https://clickhouse.com/blog/clickhouse-and-open-telemtry)、并[通过集成 Grafana 做可视化](https://clickhouse.com/blog/clickhouse-grafana-plugin-4-0)——这套做法帮我们自己的可观测团队从成熟的 SaaS 方案迁移到了自建的 [LogHouse](https://clickhouse.com/blog/building-a-logging-platform-with-clickhouse-and-saving-millions-over-datadog#performance-and-cost)，过程中实现了惊人的 **200 倍**成本下降。

这套技术栈依然有效、也依然在产生价值（尤其当用户有多个可观测性存储时），但我们看到了改进空间，特别是在简化工作流、发挥 ClickHouse 独有能力、以及补上会话回放这几件事上——后者是我们考察过的现有开源工具都没提供的。

> 「ClickHouse 的分析能力和开放生态，使它成为可观测性领域的强大技术。但终端用户体验上，它还缺少一些更成熟方案所具备的完整功能。HyperDX 非常令人兴奋，它把更强的查询体验和更直观的 UI 结合起来，服务于探索式的可观测性工作流。」
>
> **Viktor Eriksson，Lovable**

## 为什么是 HyperDX？

就在这时我们发现了 HyperDX——一个专为 ClickHouse 打造的开源可观测性层。HyperDX 在 2024 年底开源了他们的 V2 UI，在内部试用之后，我们确信这就是缺失的那一块。整个搭建过程非常顺畅，我们的开发者立刻感受到了好处。更重要的是，我们意识到用户理应获得同样的体验。

与 HyperDX 团队交流之后，很明显我们共享同一套愿景：

1. **基于标准的数据采集** —— ClickHouse 和 HyperDX 都坚定投入 OpenTelemetry，并且 ClickHouse 目前维护着 ClickHouse OpenTelemetry exporter。
2. **开源优先** —— 一套健壮的可观测性技术栈应当对所有人可用，云服务则提供简单、划算的运维体验。
3. **灵活的数据访问** —— 用户应当能直接访问自己的可观测性数据，并有多种方式分析它；我们仍然深度投入 Grafana，认为它是市场上最好的跨数据源可观测性 UI。
4. **极快的性能** —— 几秒钟内查询数 TB 数据，让实时排障变得顺畅。

![HyperDX 查询界面演示](https://clickhouse.com/uploads/output_3efd2b01cf.gif)

## 接下来会发生什么？

这次收购是加速，而不是打断。HyperDX 团队将加入 ClickHouse，共同构建开源可观测性的未来。以下是你可以预期的：

- **HyperDX Cloud** 将继续服务客户并接纳新客户。
- **开源项目** 继续保持活跃维护与开发。
- **路线图扩展**，为工程师带来更强大的可观测性工具。

我们对这一新篇章感到兴奋，也迫不及待想看到这次合作如何赋能我们的用户和更广泛的开源社区。

如果你想试试 HyperDX，可以[在云上免费开始](https://www.hyperdx.io/register)，或者[在你自己的基础设施上自托管](https://github.com/hyperdxio/hyperdx/tree/v2)。

订阅我们的[邮件列表](https://discover.clickhouse.com/newsletter.html)，获取双方共同路线图的最新消息！

> 💡 **译注**：这里反复强调「可观测性是一个数据问题」，背后的量级逻辑值得说清：日志、指标、追踪三类信号里，日志和追踪的日增量往往是 TB 到 PB 级，而查询又多是「最近 1 小时、带若干 tag 过滤、按时间聚合」这类高基数扫描。传统方案要么按写入量收费（SaaS），要么被迫保留很短的热数据；ClickHouse 用自己的列存加稀疏主键索引把单位查询成本压下来，所以同样的预算能多留几倍的数据、多查几个维度。成本曲线被压平之后才谈得上「会话回放」这种极其耗存储、但排障时最有效的手段——这正是 HyperDX 此前缺一块拼图的地方。

---

## 总结

- 收购补的是「数据库之外的最后一公里」：ClickHouse 长期只提供采集（OpenTelemetry）与展示（Grafana 插件），缺少自带的告警、工作流和会话回放。
- 数字说明了动机：相比传统可观测性方案 **10 倍**成本节省，相比 Datadog 的 LogHouse 案例达到 **200 倍**。
- HyperDX 不是外部工具接进 ClickHouse，而是原生建在 ClickHouse 上——这意味着 UI 的查询模式可以针对 ClickHouse 的索引与排序键优化，不必为兼容多种后端做妥协。
- 集成不等于收编：HyperDX Cloud 与开源项目都继续存在，Grafana 仍被明确推荐为跨数据源 UI，说明 ClickHouse 选择的是增加入口而非替换入口。
- 对用户来说近期的实际变化为零；值得观察的是路线图里「更多可观测性工具」会先落在哪一层——告警规则、采样策略，还是与 ClickHouse Cloud 的托管集成。
