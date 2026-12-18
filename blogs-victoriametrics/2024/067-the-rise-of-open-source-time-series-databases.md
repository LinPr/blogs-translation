# 开源 Time Series 数据库的崛起

> 原文标题：The Rise of Open Source Time Series Databases
> 原文链接：https://victoriametrics.com/blog/the-rise-of-open-source-time-series-databases/
> 发布日期：2024-09-11

---


## 核心要点

- 现在想象你的应用对外提供 1000 个路径，每个路径可能返回 20 种不同的 HTTP code，并且由 100 台机器提供服务
- ClickHouse 的架构非常高效，让我们能把分析集群从 12 台服务器缩到 1 台
- InfluxDB 于 2013 年发布，是第一个主流 time series 数据库
- 要解释 time series 数据库，我们得回到 2010 年代初——那时如今流行的这些 time series 数据库还不存在
- 在 2010 年代初，大多数数据库是传统关系型数据库，它们并不是为处理这种数据量而设计的

## 导读

Time series 数据库让你能高效地存储与查询 metrics。举例来说，如果你想预测服务器的负载，或者识别生产服务中间歇性出现的故障，time series 数据库能帮上忙。除了基础设施监控之外，time series 数据库在金融、IoT 应用、制造业等领域都极具价值。（全文分 8 个小节展开。）

---

许多 time series 数据库（包括 VictoriaMetrics）都是开源的。本文会讲清 time series 数据库的来龙去脉，以及为什么这么多产品选择开源。我们也会分享对这个领域未来的内部看法。

## 什么是 time series 数据库？

提到数据库，人们想到的是 PostgreSQL、Oracle 这类关系型数据库。关系型数据库以表的形式存储数据，每行是所描述数据的一个实例，每列描述数据的一个不同侧面。举例来说，你可能有一张 `employees` 表，含 `name`、`role`、`salary` 三列。每行代表不同的员工：

| Name | Role | Salary |
| --- | --- | --- |
| Alice | Charlie | $100,000 |
| Bob | Moral support | $50,000 |
| Charlie | Dog | $0 |

这个模型对很多类型的数据都很合适。只要数据量不太大，它就能支持快速查询特定信息，并且在单元格里的值变化时容易更新。然而，当数据规模达到数十亿甚至数万亿行（time series 数据的典型规模）时，性能就会下降。

Time series 数据库是专门为 time series 数据设计的数据库。Time series 数据是一串带时间戳的测量值或观测值。在 VictoriaMetrics 这样的数据库里，这些测量值还可以带有关联的元数据，也就是 label。

Time series 数据库能摄取与查询海量数据，并利用巧妙的手段，在存储同样数据时比关系型数据库消耗更少资源。当然天下没有免费的午餐，time series 数据库并不适合所有数据类型。例如 time series 数据库：

- 更新已存储数据所需时间很长
- 只能存储数字，不能存其他类型的数据

这些取舍对典型 time series 数据（例如股价，或特定 endpoint 的请求数）来说很合适。但它们不适合我们前面那个员工示例。

## Time series 数据库简史

要解释 time series 数据库，我们得回到 2010 年代初——那时如今流行的这些 time series 数据库还不存在。当年基础设施监控往往只支持实时查看。运气好的话，你可能有块仪表盘显示当前系统的状态，但历史数据很难获得。许多问题（比如间歇性故障）可能长期无人察觉。

要跨时间追踪系统状态，意味着要存下数十亿甚至数万亿行。在 2010 年代初，大多数数据库是传统关系型数据库，它们并不是为处理这种数据量而设计的。

### 第一个 time-series 数据库

[InfluxDB](https://en.wikipedia.org/wiki/InfluxDB) 于 2013 年发布，是第一个主流 time series 数据库。在此之前也有过一些尝试，但要么不为人知，要么面向小众场景。对我们这个故事重要的地方是：InfluxDB 当时是、现在仍是开源项目。开源对 InfluxDB 乃至整个 time series 数据库的流行功不可没。

然而和任何软件一样，InfluxDB 并非完美。用户抱怨的主要来源之一是这个数据库的稳定性。搜索「[influxdb crash](https://www.google.com/search?q=influxdb+crash)」至今仍能搜到大量困惑而沮丧的用户。更糟的是，每个大版本发布都会破坏向后兼容性，而自动升级工具总是迟到、缺失或有 bug。版本升级过程对用户来说既耗时又令人沮丧。

### Prometheus

差不多在 InfluxDB 起步的同一时期，SoundCloud 的工程师们[正在开发](https://thenewstack.io/prometheus-at-10-whats-been-its-impact-on-observability/)自己的内部基础设施监控系统，名为 Prometheus。InfluxDB 旨在覆盖所有 time series 用例，而 Prometheus 明确聚焦于 metrics 与事件监控。例如，Prometheus 只支持把 metrics 记录为浮点数，而 InfluxDB 支持多种数据类型。

因为聚焦范围更窄，Prometheus 获得了比 InfluxDB 更好的稳定性与效率。它以比 InfluxDB 更容易运行、配置、升级和排障而闻名。Prometheus 出色的开发者体验使它成为当今事实上的可观测性方案。

## VictoriaMetrics 登场

Prometheus 是个出色的产品，但在处理大量数据时，仍有可能触及它的性能极限。在创立 VictoriaMetrics 之前，我和另一位联合创始人 Roman 在一家广告技术公司工作。我们参与的系统每秒处理数百万请求，带来了可观的可观测性与分析挑战。

我们的团队很早就采用 Prometheus 做可观测性。它彻底改变了我们的工作流，让我们看到的不只是系统当前状态，还能查看并分析历史数据。历史可观测性数据对于构建可靠、高性能的系统至关重要。Prometheus 帮了我们大忙，我们在里面存了太多数据，以至于撞到了它的上限。

在采用 Prometheus 的同时，我们还把分析型工作负载从 PostgreSQL 迁移到了 ClickHouse。ClickHouse 的架构非常高效，让我们能把分析集群从 12 台服务器缩到 1 台。这让我们开始思考：「*如果有一个 Prometheus，但采用 ClickHouse 的架构，会怎样？*」

这个问题就是 VictoriaMetrics 的起点——一个新 time series 数据库，它继承了 Prometheus 的遗产，同时吸收了一些让 ClickHouse 如此高效的设计。举例来说，VictoriaMetrics：

- 使用先进压缩技术，占用更少磁盘空间与更少内存
- 以块（block）为单位存储与处理数据，兼顾速度与效率
- 利用所有可用 CPU 核来最大化性能

VictoriaMetrics 的血统赋予了它出色的效率、简单性与性能。我们的[基准测试](https://victoriametrics.com/blog/reducing-costs-p1/)显示，VictoriaMetrics 使用的磁盘空间比 Prometheus 少 2.5 倍，查询速度快 16 倍。

## 格局

InfluxDB、Prometheus 与 VictoriaMetrics 只是如今众多 time series 数据库中的三个。VictoriaMetrics 诞生于 time series 数据库的爆发期。2010 年代后期涌现了许多开源 time series 数据库，包括 VictoriaMetrics、TimescaleDB、QuestDB 等。

许多其他类别的软件都由专有方案主导。所以你可能会好奇：专有的 time series 数据库都去哪儿了？答案是：确实有成功的专有 time series 数据库，但它们在细分场景中竞争。例如 [kdb+](https://en.wikipedia.org/wiki/Kdb%2B) 在高频交易公司中非常流行。

## Time series 数据库的未来

预测未来并不容易，但观察今天的痛点能为「接下来会解决什么问题」提供线索。今天的 time series 数据库有两个众所周知的痛点：高 cardinality 问题，以及高 time series churn rate。

### 高 cardinality

Time series 数据库的性能通常与活跃 time series 数量直接相关。对 VictoriaMetrics 或 Prometheus 这样的数据库来说，活跃 time series 数量是唯一 label 组合数量的乘积。举例来说，看下面这个 metric：

```
requests_total{path="/", code="200", machine="vm01"}
```

上面的 metric 统计的是在名为 `vm01` 的机器上、根路径、返回 HTTP 200 的请求总数。`path`、`code` 与 `machine` 各自是一个 **label**——包含 metric 元数据的键值对。这个 metric 会关联到单条 time series。

现在想象你的应用对外提供 1000 个路径，每个路径可能返回 20 种不同的 HTTP code，并且由 100 台机器提供服务。这意味着仅仅为了统计请求总数，你的监控基础设施就得处理 1000 x 20 x 100 = 2,000,000 条 time series。

活跃 time series 的数量称为 cardinality。[高 cardinality](https://victoriametrics.com/categories/high-cardinality/)（即大量活跃 time series）会导致数据库变慢甚至失效。

VictoriaMetrics 通过原始性能帮你应对高 cardinality——单机支持[超过 1000 万](https://valyala.medium.com/insert-benchmarks-with-inch-influxdb-vs-victoriametrics-e31a41ae2893)活跃 time series。话虽如此，改一个 label 就意外大幅提高 cardinality 仍然很容易，所以这还不是一个已解决的问题。

## Time series churn

追踪基础设施 metrics 通常需要记录是哪个机器产生了该 metric。在 VictoriaMetrics 这样的数据库里，这是通过把机器名记录到 label 中实现的。当应用运行在物理机上时，机器名相对固定，但容器与 Kubernetes 彻底改变了这一局面。

Kubernetes 中与物理机对应的概念是 pod。Pod 是容器的运行实例，具有唯一标识。由于其轻量特性，pod 的创建与销毁比物理机容易得多。

在 Kubernetes 中，pod 重启会生成新名字。新的 pod 名意味着新的 label 值，使旧 time series 失效并创建新的。一年下来，一个典型的 Kubernetes 安装会因此产生并失效**数百亿**条 time series。海量 time series 会让历史数据查询变难，并拖慢数据库。

这个问题不像高 cardinality 那样显眼。time series 数据库的典型用例是查询几小时或几天的历史数据，这会减少涉及的 time series 数量。但随着用户对 time series 数据库提出更高要求、在更长的时间跨度上做更深入的分析，我们预期这个问题会越来越普遍。

## 宽事件（Wide events）

最近关于 wide events 概念的讨论很多。wide event 有点像结构化日志条目。它记录在某个特定时间发生的事情，以及以键值对形式存在的关联属性。它们被称为「宽」事件而不只是「事件」，是因为它们被设计为捕获事件周围的所有上下文，导致每个事件有很多属性。

Wide events 是可观测性领域令人兴奋的进展，因为它们能帮助替代难以查询的非结构化日志与 trace。我们并不认为 wide events 会取代 metrics，因为存储一个 wide event 所需空间比 metric 大几个数量级。得益于巧妙的压缩，一个 metric 在 VictoriaMetrics 中可以用**不到一个字节**存下。

如果你有兴趣用 wide events 增强日志能力，值得看看 VictoriaLogs。VictoriaLogs 允许你为每条日志条目存储任意键值对，然后你可以在查询时对它们过滤与分组。[VictoriaLogs](https://victoriametrics.com/products/victorialogs/) 也支持非结构化日志，让你按自己的节奏迁移。

## 结论

Time series 数据库是每位软件工程师工具箱里的必备工具。它们的发展由用户需求与无数开源贡献者塑造，形成了今天我们看到的健康生态。

如果你对 time series 数据库感兴趣，何不试试 VictoriaMetrics？VictoriaMetrics 极其高效、部署简单，而且完全开源。看看我们的[快速上手指南](https://docs.victoriametrics.com/quick-start/)，或者与我们的团队[预约演示](https://victoriametrics.com/contact-us/)。

```
     2013                2012-2015            2018+
       │                    │                   │
       ▼                    ▼                   ▼
  ┌─────────┐         ┌──────────┐        ┌──────────────┐
  │InfluxDB │         │Prometheus│        │VictoriaMetrics│
  │通用 time│         │仅 metrics│        │Prometheus 语义│
  │series   │         │浮点数    │        │+ ClickHouse  │
  │多数据类型│         │稳定性优先 │        │  式块存储     │
  └─────────┘         └──────────┘        └──────────────┘
       │                    │                   │
       └──────────┬─────────┴───────────────────┘
                  ▼
        ┌──────────────────────┐
        │ 共同面对的两大痛点      │
        │  • 高 cardinality     │
        │  • 高 churn rate      │
        └──────────────────────┘
```

上图把三条技术路线与它们共同继承的问题并排放在一起：InfluxDB 走通用路线，Prometheus 走窄而稳的 metrics 路线，VictoriaMetrics 则在兼容 Prometheus 语义的前提下换掉了存储与压缩引擎。

> 💡 **译注**：`churn rate` 常被误解为「写入速率」。它衡量的是**旧 series 失效、新 series 顶替**的速度，与写入 QPS 无关。文中 Kubernetes pod 重启的例子很典型：写入量可能完全没变，但每次重启都让一批 series 永远不再更新，索引里的 series 条目却持续累积——这正是「数百亿」这个数字的来源，也是需要 stale marker 与 series 清理机制的原因。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [time series](https://victoriametrics.com/blog/tags/time-series/)
- [timeseries](https://victoriametrics.com/blog/tags/timeseries/)
- [database](https://victoriametrics.com/blog/tags/database/)
- [open source](https://victoriametrics.com/blog/tags/open-source/)

---

## 总结

**关键结论**

- 现在想象你的应用对外提供 1000 个路径，每个路径可能返回 20 种不同的 HTTP code，并且由 100 台机器提供服务
- ClickHouse 的架构非常高效，让我们能把分析集群从 12 台服务器缩到 1 台
- InfluxDB 于 2013 年发布，是第一个主流 time series 数据库

**行文脉络**

- 什么是 time series 数据库？
- Time series 数据库简史
- VictoriaMetrics 登场
- 格局
- Time series 数据库的未来
- Time series churn
- 宽事件（Wide events）
- 结论

*（本段由正文结构与核心要点自动整理。）*
