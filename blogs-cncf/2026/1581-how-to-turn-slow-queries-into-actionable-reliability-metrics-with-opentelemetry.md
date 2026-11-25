# 如何用 OpenTelemetry 把慢查询变成可行动的可靠性指标

> 原文标题：How to turn slow queries into actionable reliability metrics with OpenTelemetry
> 原文链接：https://www.cncf.io/blog/2026/08/21/how-to-turn-slow-queries-into-actionable-reliability-metrics-with-opentelemetry/
> 发布日期：2026-08-21
> 原文作者：Severin Neumann（Causely）

---

## 核心要点

- 慢查询不是单一问题而是一类症状：多余工作量、资源争用、环境压力、执行计划回退、N+1 病态模式，五种成因的修法完全不同。
- 数据库自带工具（slow query log、`pg_stat_statements`、`EXPLAIN`）只回答「库内什么贵」，答不了「哪个服务触发的、面向用户还是后台」，这个缺口现在可以自动化补齐。
- 按平均耗时排序会骗人：2.3s 跑 5 次的报表排在 150ms 跑 10000 次的搜索前面，后者的总影响是前者的上百倍。
- 用 Collector 的 `spanmetrics` connector 从 trace 蒸馏出指标，再叠加 PromQL 自适应基线（均值 ± N 倍标准差），就能回答「什么变了」而不是「什么慢」。
- 上生产前三件事：把原始 SQL 从标签里规范化掉（否则 cardinality 爆炸）、在 Collector 边缘脱敏、给自适应基线留 24–48 小时预热期。

## 导读

这篇文章不讨论「再多采点遥测」，而是讨论「在决策的那一刻，哪些数据真正有用」。作者用一个可复现的 lab（Go 写的 Album API + PostgreSQL + docker-otel-lgtm）演示三步递进：先按耗时列出慢 SQL，再按「平均耗时 × 调用次数」算出流量加权影响，最后用 `spanmetrics` connector 把 span 蒸馏成指标、叠加自适应基线做异常检测。三步各自解决一个问题，也各自暴露下一个缺口——最后一步留下的缺口是「知道什么变了，但不知道为什么变」。读完你能得到一套可直接复制到生产环境的 Collector 配置、TraceQL 查询和 PromQL 规则思路。

---

慢 SQL 会破坏用户体验、引发级联故障，把简单操作变成生产事故。传统的解法是什么？多采点遥测。但更多遥测只意味着更多东西要看，并不等于更多理解。

与其把 trace 当成一份「将来某天也许会分析」的数据流，我们应该对「决策那一刻什么重要」有明确主张。正如我们在 [The Signal in the Storm](https://www.causely.ai/blog/the-signal-in-the-storm) 中所论述的，原始遥测只有在我们从中提取出有意义的模式之后才变得有用。

在这篇指南里，你会搭出一条可重复的工作流：把 OpenTelemetry 的数据库 span 变成可做仪表盘、可告警的 span 派生指标（span-derived metrics）——于是你能识别出什么是慢的、什么最重要、以及什么刚刚回退了。

我们用慢 SQL 查询来把它讲具体，服务于两个用例：

- **优化**：哪些查询变快之后收益最大（按流量加权）？
- **事故响应**：此刻哪些查询的行为不正常？

我们会搭一个 [lab](https://github.com/causely-oss/slow-query-lab)，让你的应用发出 [OpenTelemetry](https://opentelemetry.io/) traces，再把这些 traces 蒸馏成可行动的指标：先做最简单的慢查询检测，然后加入流量加权的影响，最后加入异常检测。

想跳过理论？直接跳到下面的 Lab Setup 章节。不过这些背景能帮你理解自己在建什么。

*[嵌入视频：「The Signal in the Storm: Practical Strategies for Managing Telemetry Overload」 — Endre Sara]*

## 什么让一个查询变慢？

「慢」不是单个问题，而是一个有着根本不同成因的症状。一个 50ms 的查询对报表看板可能完全没问题，对结账流程却是灾难。正如 [High Performance MySQL](https://www.oreilly.com/library/view/high-performance-mysql/9781449332471/) 所强调的，理解查询为什么慢，决定了该怎么修。以下是导致慢查询最常见的几类问题。

### 多余的工作量

数据库做了超出必要的事情——通常是缺少或无法使用索引导致的全表扫描。没有 `customer_id` 上的索引时，一句简单的 `SELECT * FROM orders WHERE customer_id = $1` 会从 1 万行的 20ms 涨到 1000 万行的几分钟。查询本身没变，数据量变了。基础原理见 Use The Index, Luke!。

聚合和 join 会放大这个问题。即便是走了索引的查询，也可能在优化器误判基数、选错 join 策略时爆炸。

### 资源争用

完全优化过的查询，在等资源时照样会慢。锁争用会阻塞查询，直到其他事务释放行；连接池耗尽会在查询还没开始时就增加延迟。一个 95% 时间都在等锁的查询，靠查询优化是修不好的——它需要重新设计事务。

### 环境压力

CPU 饱和、I/O 瓶颈、内存压力会让任何查询变慢。同一条 SQL、同一个执行计划，在资源争用下的表现完全不同。

### 执行计划回退

当执行计划变化时，性能会退化——即使查询和数据都没变。参数敏感的计划会为某一组值做优化，对另一组值就失效。批量导入后统计信息过期，会让优化器选出糟糕的策略。PostgreSQL Performance Tips 文档里讲了如何捕获这类回退。

### 病态模式

有些慢不会出现在慢查询日志里。N+1 问题串行执行 100 个很快的查询（每个 2ms），加上 200ms 延迟再加上网络开销。没有任何单个查询「慢」，但模式是灾难性的。

> 💡 **译注**：这五类成因对应五种完全不同的处置手段——加索引、改事务边界、扩容或隔离、更新统计信息、改数据访问模式（batch / join 预取）。把它们混成一个「慢查询」标签去排序，正是后文说「按平均耗时排序会骗人」的根本原因：指标上的慢，可能来自应用层的数据访问方式，跟 SQL 文本毫无关系。

## 经典工作流：数据库原生工具 + 人工分诊

数据库自带优秀的诊断工具：慢查询日志、像 PostgreSQL 的 `pg_stat_statements` 这样的查询存储、用 `EXPLAIN` 做计划检查。它们能告诉你数据库内部什么贵。

它们提供不了的是上下文：哪个服务触发了这个慢查询？它面向用户还是后台任务？它和你正在排查的延迟尖峰相关吗？你得到的只是一份慢查询清单，却没有任何信号告诉你哪些最重要。

通常，这个缺口靠人手工搭桥：某个开发者注意到一个慢接口，把查询拿给 DBA，两人一起优化。这能行，但「手工建立关联」这件事，恰恰是我们可以自动化的部分。

## 给慢查询补上上下文

数据库工具告诉你什么是慢的，但不告诉你它为什么重要。当你在日志里发现一个慢查询时，你缺的是关键上下文：哪个服务触发了它？面向用户还是后台？和你正在查的延迟尖峰相关吗？

分布式 traces 提供了这些上下文。每个数据库 span 都嵌在一个请求上下文里——它知道是哪个服务、哪个接口、哪个用户触发的。

与其事后去关联数据库日志和 traces，我们直接从 traces 里分析慢查询，应用上下文是内置的。

## 基础构件

理解了这套理念和「带上下文的 trace」的价值之后，我们来看看实现慢查询分析要用的构件。

### 可观测性栈

我们的 lab 使用 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 搭配 [docker-otel-lgtm](https://github.com/grafana/docker-otel-lgtm)——这是 Grafana 提供的预打包栈，把 Loki、Grafana、Tempo 和 Mimir 装进一个容器。这样我们以最小的配置就得到一个完整的可观测性环境。

### 应用

示例应用是一个简单的 Go 版 「Album API」，从 PostgreSQL 提供音乐专辑数据。它被有意设计成会产生生产环境里常见的那种间歇性慢查询。服务用 [otelsql](https://github.com/XSAM/otelsql) 给数据库调用做插桩，发出的 span 遵循[稳定的 OpenTelemetry 数据库语义约定](https://opentelemetry.io/docs/specs/semconv/database/)。

### 仪表盘

我们会做三个仪表盘，每个加一层洞察：

- 一个按耗时看查询的简单视图
- 按流量加权的查询，用来发现优化机会
- 异常检测，用来找出偏离正常行为的查询

## Lab 搭建

把理论落到实践。我们会克隆一个[示例应用](https://github.com/causely-oss/slow-query-lab)，启动可观测性栈，探索三种逐步深入的分析方法。你只需要装好 [Docker](https://www.docker.com/)。

### 克隆并运行

```
git clone https://github.com/causely-oss/slow-query-lab
 
cd slow-query-lab
 
docker-compose up -d
```

启动之后，打开 http://localhost:3001 上的 Grafana——我们的仪表盘就在那里。

## 按耗时看查询

第一个仪表盘采取最直接的做法：向 Tempo 查询数据库 span，再聚合找出耗时最长的查询。这大概是你第一次用 traces 做慢查询分析时会自然写出来的东西。

### 它展示了什么

Slow SQL – By Duration 仪表盘用 TraceQL 直接查 traces：

```
{ span.db.system != "" } | select(span.db.query.text, span.db.statement)
```

它找出所有带数据库属性的 span，然后用 Grafana 的 transformations 做：

- **按**根操作（API 接口）和 SQL 语句**分组**
- 把耗时**聚合成** mean、max 和 count
- **按**平均耗时**排序**（最慢在前）

结果是一张表，展示你最慢的查询、触发它们的接口、以及它们出现的频率。

*[图：按根操作排序的最慢查询]*

**好在哪**

这个方法让你立刻获得带完整应用上下文的查询可见性：

- 你能确切看到哪些 SQL 语句花的时间最多
- 你知道哪些 API 接口触发了它们
- 你有 count 来理解频率
- 你能点进单条 trace 去调试

相比原始的数据库日志，这已经是第一步改进，因为你现在看到的是让慢查询变得可行动的应用上下文。

### 局限

问题在这里：按平均耗时排序并不能告诉你哪些查询最重要。

考虑两个查询：

| 查询 | 平均耗时 | 次数 |
| --- | --- | --- |
| 复杂报表 | 2.3s | 5 |
| 搜索 | 150ms | 10,000 |

复杂报表按平均耗时「更慢」，所以排在第一。但搜索查询尽管平均更快，运行次数是对方的 2000 倍。它对用户的总影响大得多。

这个仪表盘告诉你什么是慢的，但没告诉你什么是影响大的。要做到后者，我们需要考虑流量规模。

{{< figure src="/images/posts/cncf/1581-how-to-turn-slow-queries-into-actionable-reliability-metrics-with-opentelemetry/01-two-orderings.svg" caption="同一批查询的两种排序：按平均耗时，罕见的 2.3s 报表排第一；按「平均耗时 × 次数」，高频的 150ms 搜索以 150 万总量反超。" >}}

## 流量加权的影响分析

第二个仪表盘通过引入影响分来解决这个局限：影响分 = 平均耗时 × 调用次数。

### 它展示了什么

Slow SQL – Traffic Weighted 仪表盘使用同样的 TraceQL 查询，但增加了一个计算字段：

```
Impact = Avg Duration × Count
```

这个简单公式抓住了一个关键洞察：一个跑几千次的中等慢查询，总影响大于一个很少跑的极慢查询。仪表盘按影响分排序，把对用户最重要的查询浮上来。

仪表盘还增加了：

- **服务拆分**：看每个查询是哪个服务触发的
- **延迟分布**：把耗时随时间的变化可视化，而不只是平均值
- **按影响排序的 top 查询**：一眼看出优化该往哪投

*[图：按根操作排序的最高影响查询]*

### 好在哪

流量加权的影响为优化工作提供了好得多的优先级信号：

- 高频中等慢的查询会浮到那些罕见但极慢的查询之上
- 你能用具体的影响数字为优化工作争取资源
- 服务和接口上下文帮你把问题路由到对的团队

当有人问「我们先优化哪些慢查询」，这个仪表盘能给你一个有依据的答案。这正是做性能改进规划时需要的。

### 局限

但这个仪表盘是给优化用的，不是给事故响应用的。即便有了流量加权影响，它也回答不了一个关键问题：

***「什么变了？」***

假设你的搜索查询影响分是 150,000。这正常吗？比昨天高吗？比上周高吗？仪表盘给你的是当前状态的快照，它没有基线的概念。

这在事故期间影响巨大。当延迟飙升时，你想知道的不是「搜索查询变慢了」，而是「搜索查询比正常情况更慢了」。你需要区分：

- 一直就慢的查询（已知行为，也许可以接受）
- 刚刚变慢的查询（新问题，需要排查）

没有基线，所有慢查询看起来都一样。你只能手工把当前值和自己记忆中的「正常」作比较，或者翻历史数据来建立上下文。

这就是第三个仪表盘要补的缺口。

## 用异常基线做症状检测

因为这些局限，第三个仪表盘换了个做法：不只查 traces，而是从 span 里蒸馏出指标，然后对指标做异常检测，找出偏离正常行为的部分。

### 配置

这个仪表盘我们给 OpenTelemetry Collector 加上 spanmetrics connector。以下是 collector 配置中相关的部分：

```
connectors:
  spanmetrics:
    dimensions:
      - name: db.system
        default: "unknown"
      - name: db.query.text
      - name: db.statement
      - name: db.name
        default: "unknown"
    exemplars:
      enabled: true
 
service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [transform, batch]
      exporters: [spanmetrics, otlphttp/lgtm]
    metrics:
      receivers: [spanmetrics]
      processors: [batch]
      exporters: [otlphttp/lgtm]
```

spanmetrics connector 会检查每一个数据库 span，为查询延迟生成直方图指标，标签包括：

- **service_name**：哪个服务发起的查询
- **db_system**：数据库类型（postgresql）
- **db_query_text** 或 **db_statement**：SQL 查询
- **db_name**：数据库名

这些指标存进 Mimir（docker-otel-lgtm 里那个兼容 Prometheus 的后端），我们可以在那里施加基于 PromQL 的异常检测。

### 用自适应基线做异常检测

示例应用里包含了来自 Grafana [PromQL Anomaly Detection](https://github.com/grafana/promql-anomaly-detection) 框架的 Prometheus recording rules。这些规则计算：

- **基线**：历史值的平滑平均（什么是「正常」）
- **上界**：基线 + N 倍标准差（上阈值）
- **下界**：基线 − N 倍标准差（下阈值）

当当前值超出这个带，就出现异常——一个「有东西变了」的清晰信号。

### 它展示了什么

Slow SQL – Anomaly Detection 仪表盘显示：

- **当前延迟**与自适应基线带叠画在一起
- 延迟超出正常范围时的**异常指示**
- **按查询拆分**，让你看到具体哪些查询异常

关键的洞察是这种视觉对比：它不只说「p95 延迟是 450ms」，而是说「p95 延迟是 450ms，超过了 200–350ms 的预期区间」。

*[图：带异常带的查询延迟]*

### 为什么这样更好

这个仪表盘回答了前一个回答不了的问题：「什么变了？」

- 一直就慢的查询（基线 450ms）在跑到 450ms 时不会触发异常
- 正常很快的查询（基线 50ms）如果突然跑到 200ms 就会触发异常
- 你自动获得了「什么是正常」的上下文，不用维护手工阈值

异常检测扮演的是症状探测器的角色。它告诉你：「这个查询的行为和它平常不一样。」这是一个你立刻能行动的高信号洞察。

### 从指标到症状

注意这套架构达成了什么：

- **原始遥测**（traces）从应用流出
- **蒸馏**（spanmetrics connector）从这些 traces 里提取指标
- **异常检测**（Prometheus 规则）识别对基线的偏离
- **症状**（异常查询）浮出来供排查

我们从成千上万个 trace span，收敛到少数几个异常信号，而这些信号精确告诉你该往哪看。

{{< figure src="/images/posts/cncf/1581-how-to-turn-slow-queries-into-actionable-reliability-metrics-with-opentelemetry/02-distillation.svg" caption="三级蒸馏：原始 span 在 Collector 里被 spanmetrics 折叠成带 db 维度的直方图，再由 PromQL recording rule 算出基线带，最终只把越界的查询作为症状送出。" >}}

## 搬到生产环境

### 指标基数

把原始 SQL 放进指标标签会撑爆你的指标后端——`SELECT * FROM orders WHERE customer_id = 12345` 会为每个客户变成一条独立序列。用 prepared statements（这样插桩捕获的是模板而不是字面量）、规范化查询文本，或者用 spanmetrics connector 的 `aggregation_cardinality_limit`。

### 隐私

SQL 里可能包含敏感数据。Collector 是做脱敏的理想位置：在往下游发送之前丢弃或变换敏感属性。这和「蒸馏」的理念一致：在边缘清洗，而不是在中心。

### 异常检测基线

自适应规则需要 24–48 小时的数据来建立基线。先给更宽的带，随着置信度提升再收紧。

> 💡 **译注**：把 SQL 文本作为维度标签，等于让每条不同的 SQL 创建一个时间序列——这正是 Prometheus 类后端最怕的 cardinality 爆炸。prepared statement 的模板化让 `WHERE id = ?` 只产生一条序列；如果应用改不动，就在 Collector 侧用 `transform` processor 对 `db.query.text` 做正则替换，或者干脆只保留指纹（fingerprint）。顺序很重要：先降基数，再谈异常检测，否则基线规则会被大量稀疏序列拖垮。

## 剩下的缺口：从症状到根因

即便有了异常检测，你看到的仍然只是症状。在真实的事故场景里，尤其在大规模环境中，慢查询只是同时冒出来的众多症状之一。你不只要搞清这一个症状的成因，还要在一堆告警里做分诊，关联多个症状才能找到真正的根因。

当仪表盘显示「搜索查询延迟尖峰」，你知道有东西变了。但你不知道它为什么变。根因可能是：

- 模式迁移之后缺了索引
- 统计信息过期导致执行计划回退
- 并发批处理任务造成的锁争用
- 数据库主机上吵闹邻居带来的资源压力
- 上游服务退化引发重试风暴

把症状（「搜索查询很慢」）连到根因（「昨晚的迁移把索引删了」）需要因果推理——理解系统组件之间的关系，并从事发结果反向追溯因果链。

你完全可以自己做这套推理。看部署时间戳、检查 schema 变更、查资源指标、与其他症状做关联。好工程师每天都在这么做。

但它是手工的、耗时的、不可扩展的。

### 用 Causely 超越症状

这种「蒸馏症状」的模式是根因分析的基础——[Causely](https://www.causely.ai/try) 在它之上构建了一个因果模型，自动把慢查询这类症状追溯回真正的根因。[自己试试](https://www.causely.ai/try)。

## 总结

- **按耗时排序只能告诉你「什么慢」，不能告诉你「什么重要」**：优化排序必须乘以调用次数，否则你会把工程师的时间投在一天跑五次的长报表上。
- **异常检测补的是另一个维度**：它回答「什么变了」，用的是自适应基线而不是手工阈值，让「一直慢」和「刚变慢」分开。
- **span 到指标的蒸馏放在 Collector 里**：`spanmetrics` connector 一条配置就能产出带 `service_name` / `db_*` 维度的直方图，后端不需要理解 trace 结构。
- **基数与隐私是上线的硬门槛**：原始 SQL 进标签会线性放大序列数，prepared statement + 规范化 + 边缘脱敏是必须做的三件事，顺序是先降基数再谈检测。
- **症状 ≠ 根因**：这套流水线能给出高信号的起点，但把「搜索变慢」连到「昨晚迁移删了索引」仍需因果推理，这正是它停下的地方，也是下一层工具（因果模型）的入口。

一句话概括：不要收集更多遥测，而是在决策的那一刻，把 trace 蒸馏成三种回答——什么慢、什么值得修、什么刚刚变了。
