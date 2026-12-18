# 什么是可观测性？它不只是 metrics、logs 和 traces

> 原文标题：What Is Observability? It’s More Than Metrics, Logs, and Traces
> 原文链接：https://victoriametrics.com/blog/what-is-observability/
> 发布日期：2026-10-16

---


## 核心要点

- p95 延迟超过 500 ms
- 一条 trace 可能显示某个请求从头到尾花了 1.8 秒——而其中 1.4 秒花在等待 payment 服务上
- 错误率在 14:32 上升了
- 这些值表示 checkout 服务 HTTP 500 响应的累计计数
- 你的 metrics 显示 p95 延迟在十分钟前开始上升

## 导读

p95 延迟超过 500 ms；一条 trace 可能显示某个请求从头到尾花了 1.8 秒——而其中 1.4 秒花在等待 payment 服务上；错误率在 14:32 上升了。全文分 10 个小节展开。

---

现代系统由于自身的分布式特性，很少以简单的方式失败。

一个请求可能在最终抵达用户之前，先经过 API 网关、若干个微服务、一个数据库、一个消息队列，以及一个第三方服务。

当某个东西变慢或坏掉时，知道**某个地方出问题了**只是开始。

你需要弄清楚：

**发生了什么？在哪里发生的？为什么会发生？**

这就是可观测性（observability）登场的地方。

## 什么是可观测性？

**可观测性是一门让系统从其产生的信号中变得可被理解的实践。**

「**实践（practice）**」这个限定很重要。

可观测性不是你装上的一个工具，也不是一块仪表盘。仅仅收集 metrics、logs 和 traces，并不会自动让一个系统变得可观测。

可观测性是一种设计与运营系统的方法：让遥测信号被暴露出来、并能相互关联，从而理解行为与依赖关系、调查问题，并提出那些他们事先未必知道需要问的问题。

Metrics、logs、traces，以及用来收集、存储和可视化它们的工具，使可观测性成为可能。

**工具使监控成为可能，而监控支撑起可观测性这门实践。**

**Monitoring != observability.**（监控 ≠ 可观测性）

## 可观测性与监控

VictoriaMetrics 联合创始人 Roman Khavronenko 这样简单地描述两者区别：

**「Monitoring != Observability。可观测性是一门实践、一种方法，不是工具本身。」**

监控回答的是这类问题：

- 服务可用吗？
- CPU 使用率是不是太高了？
- 错误率是否超过了我们的阈值？
- 磁盘空间是不是快用完了？
- 请求延迟是否在我们的 SLO 之内？

监控让你能够收集、可视化相关数据并对其告警。

监控对于运营生产系统仍然是不可或缺的。

可观测性走得更远：它给工程师提供必要的上下文，去调查**随情况不断浮现的新问题**。

设想你的 API 延迟告警触发了。

监控告诉你：

p95 延迟超过 500 ms。

有用。

但接下来呢？

你可能需要判断：

- 是哪个服务造成了变慢？
- 最近有什么改动吗？
- 是所有用户都受影响，还是只有一部分？
- 是某个数据库查询导致的吗？
- 是某个 Kubernetes pod 的行为和别人不一样吗？
- 是某个下游 API 响应变慢了吗？
- 是某次新发布引入了这个问题吗？

你大概并没有为上述条件的每一种可能组合都建一条告警。

你也不该这么做。

可观测性是把你所有数据连同这些问题一起用起来。

### 那么可观测性取代监控了吗？

没有。

而正是在这里，围绕可观测性的某些术语被搞得没必要地混乱。

监控是良好可观测性实践的一部分。

监控告诉你某件事需要注意。

可观测性帮你调查正在发生什么，以及为什么。

下图示意两者的分工——监控负责「触发」，可观测性负责「归因」：

```
   数据                   监控 (monitoring)              可观测性 (observability)
   ┌──────────┐          ┌──────────────────┐          ┌──────────────────────┐
   │ metrics  │─────────▶│ 阈值 / SLO 判定   │───触发──▶│ 关联 traces 定位到     │
   │ logs     │          │ 「有事不对」      │          │ 哪个服务/哪个 span     │
   │ traces   │          └──────────────────┘          │ 再查 logs 拿到细节     │
   └──────────┘                                        └──────────────────────┘
                                                              │
                                                              ▼
                                                      「为什么会这样」
```

## Metrics、logs 和 traces：是遥测，不是可观测性

Metrics、logs 和 traces 经常被描述为**「可观测性的三大支柱」**。

这个说法很方便，但它只是简写。

它也可能造成一种印象：把三者都收集起来，你就实现了可观测性。

并不是。

**Metrics、logs 和 traces 是遥测信号（telemetry signals）。** 我再说一遍：metrics、logs 和 traces 是遥测信号。

它们提供关于系统在做什么的不同类型的证据。工程师把这些证据作为可观测性实践的一部分来使用。

不同的信号。不同的强项。不同的问题。

目标不是勾选三个复选框。

目标是理解你的系统。

### Metrics：什么变了，什么时候变的？

Metrics 是随时间收集的数值测量。它们帮助工程师理解系统行为、识别趋势并发现变化。

几个例子：

- 请求速率
- 错误率
- CPU 使用率
- 内存使用量
- 磁盘使用率
- 队列深度
- 请求时长
- 活跃连接数
- 数据库查询延迟

Metrics 在理解趋势、发现大型系统中的变化方面尤其有用。

你可以很快看出：

- 错误率在 14:32 上升了
- 请求延迟翻倍了
- 内存消耗已经连续攀升了六个小时
- 某个集群收到的流量明显多于另一个

一条 metric 的 time series 由其 name 和 label 标识。例如：

```
http_requests_total{service="checkout",status="500"}
```

这个标识符告诉我们正在测量什么。实际的 time series 包含带时间戳的值：

```
Timestamp               Value
2026-10-05 14:30:00     120
2026-10-05 14:31:00     135
2026-10-05 14:32:00     190
```

在这个例子里，`http_requests_total` 是一个统计 HTTP 请求的 counter。这些值表示 checkout 服务 HTTP 500 响应的累计计数。

通过计算随时间的变化率，工程师可以发现服务端错误的增长。

Metrics 通常用于仪表盘、告警、容量规划和 SLO 监控。

它们的强项是**聚合，以及随时间变化的可见性**。

你未必需要每个独立请求的信息，就能知道某个东西已经变了。

但知道什么变了、什么时候变的，并不总能解释问题源自哪里或为什么会发生。这时其他遥测信号就能帮上忙。

**Metrics 帮助回答：什么变了，什么时候变的？**

### Logs：发生了什么，为什么？

Logs 是由应用、基础设施和服务生成的事件记录。

一条 log 条目可能长这样：

```
2026-09-28T14:32:17Z ERROR checkout payment request failed order_id=84721 timeout=5000ms
```

与聚合后的 metric 不同，一条 log 可以提供关于某个具体事件的详细上下文。

Logs 可以告诉你：

- 发生了什么错误
- 是哪个服务产生的
- 什么时候发生的
- 涉及哪台主机或哪个容器
- 影响了哪笔事务
- 应用当时在做什么

这让 logs 在调试和事故调查中极其有用。

挑战在于体量。

现代基础设施可以产生海量的日志数据。不考虑 retention、结构化程度、cardinality 和查询模式就全量收集，很快就会变得昂贵且难以运维。

好的可观测性并不只是收集更多数据。

而是收集**有用的**数据，并在出问题时能找到你需要的信息。

**Logs 帮助回答：发生了什么？**

### Traces：在哪里发生的？

现代请求很少停留在一个进程里。

设想一个用户在一家网店里点了**购买**。

这个请求可能经过：

```
Browser → API Gateway → Checkout → Inventory → Payment → Database
```

分布式追踪（distributed tracing）跟随请求在这些服务之间移动。

一条 **trace** 表示一个请求在分布式系统中的路径。Span 表示该 trace 内部的单个操作。

> 💡 **译注**：Trace 是「整条请求链路」，Span 是链路上的「一段操作」，每个 span 记录开始/结束时间、属性、状态，并有 `parent_span_id` 指向上游。整条 trace 一般由第一个 span 的 `trace_id` 串起来——这就是为什么传播 trace context（比如通过 HTTP header `traceparent`）是跨服务追踪的前提。

> 💡 **译注**：Span 之间是父子结构，所以「1.4 秒花在 payment」这种结论并不需要把整条链路都读一遍，引擎只要按 trace_id 捞出所有 span、算出各自耗时占比即可。

一条 trace 可能显示某个请求从头到尾花了 1.8 秒——而其中 1.4 秒花在等待 payment 服务上。

这会让调查方式发生相当大的变化。

你不再只知道：

Checkout 变慢了。

你现在知道：

Checkout 变慢了，而且请求耗时的大部分都花在 payment 服务上。

在微服务和分布式架构中，单个用户请求可能触及几十个组件，此时追踪变得格外有价值。

**Traces 帮助回答：在哪里发生的？**

下图示意一条 trace 上的 span 时间线，以及「耗时集中在哪里」如何一眼可见：

```
  时间轴 (ms)  0        200      450                1400        1800
               │         │        │                   │           │
  trace ───────┼─────────┼────────┼───────────────────┼───────────┤
               │         │        │                   │           │
  browser  ████████████                                          
  gateway    ████████████                                         
  checkout     ██████████████████████                            
  inventory              ██████                                   
  payment                          ███████████████████████████████
  database                                              ██████████
               │                                                  │
               └── span 的耗时长度 ≈ 该操作占用的时间 ─────────────┘
```

## Metrics、logs 和 traces 配合起来更好用

生产事故不会尊重遥测的边界。

看这个场景。

一条告警触发：

Checkout 延迟在上升。

### 第一步：从 metrics 开始

你的 metrics 显示 p95 延迟在十分钟前开始上升。

错误率也略有升高。

现在你知道了**什么变了、什么时候变的**。

### 第二步：用 traces 跟随请求

你检查受影响时间段的 traces。

大多数 span 看起来正常，但涉及 payment 服务的请求耗时明显更长。

现在你已经缩小了**延迟发生在哪里**。

### 第三步：调查 logs

你检查同一时间段内 payment 服务的 logs。

你发现与下游依赖连接相关的、反复出现的 timeout 消息。

现在你对**实际发生了什么**有了更多上下文。

Metrics 定位了症状。

Traces 缩小了调查范围。

Logs 提供了事件级的细节。

这比把 metrics、logs、traces 当成三个互不相关的产品来对待，更接近工程师实际调试系统的方式。

注意这里真正发生了什么：

**不是遥测在调查，是工程师在调查。**

遥测提供了证据。

这就是「拥有可观测性数据」和「实践可观测性」的区别。

下图把这套三信号协作的三步压成一张流程图：

```
  告警: checkout 延迟上升
        │
        ▼
  ┌─────────────┐   「什么变了、何时变的」
  │  metrics    │──── p95 ↑ 10min, error rate 略升
  └──────┬──────┘
         ▼
  ┌─────────────┐   「在哪里」
  │  traces     │──── 涉及 payment 的 span 明显变长 (1.4s / 1.8s)
  └──────┬──────┘
         ▼
  ┌─────────────┐   「实际发生了什么」
  │  logs       │──── payment → 下游依赖 反复 timeout
  └──────┬──────┘
         ▼
   工程师得出结论 + 修复
```

## OpenTelemetry 处在什么位置？

如果可观测性是一门实践、而 metrics/logs/traces 是遥测，那我们仍然需要一种方式来生成和搬运这些遥测数据。

这就是 OpenTelemetry 的位置。

**OpenTelemetry（OTel）** 是一个开源的可观测性框架，用于生成、收集和导出遥测数据。

它提供了通用的 API、SDK、语义约定（semantic conventions）和协议，用来处理包括 metrics、logs 和 traces 在内的遥测信号。

一个简化的架构可能长这样：

```
Application → OpenTelemetry → Observability backend
```

或者，使用 OpenTelemetry Collector：

```
Applications → OpenTelemetry Collector → Observability backend
```

OpenTelemetry Collector 可以接收遥测、处理它，并把它导出到一个或多个后端。

这就在**遥测如何产生**与**遥测最终存储和分析在哪里**之间建立了一层重要的分离。

你的插桩不必围绕着某一个专有后端来设计。

这让工程团队在可观测性架构如何演进上有了更多灵活性。

再者，OpenTelemetry 本身并不是可观测性。

它是管道。

非常有用，但仍然是管道。

> 💡 **译注**：Collector 的核心价值是「解耦」：应用只负责按 OTLP 输出，后端可以是 VictoriaMetrics / VictoriaLogs / VictoriaTraces，也可以同时是多家。换后端不需要重新插桩，这在多云和供应商迁移场景里是决定性的。

## 什么样的系统才算可观测？

从这里开始，讨论变得更有意思。

你可以每天收集数 TB 的 metrics、logs 和 traces，却在事故中依然答不上一个最基本的问题。

好的可观测性不是用「你收集了多少遥测」来衡量的。

而是用「工程师能否用这些遥测理解他们的系统」来衡量的。

有若干实践能帮上忙。

### 1. 有目的地收集遥测

更多数据并不自动更好。

在决定永久收集一切之前，先问：

**这份数据会帮我们回答什么问题？**

如果你答不好这个问题，无限期地收集它可能并不会带来多少价值。

### 2. 保留有用的上下文

当信号包含一致的上下文时，遥测会变得显著更有价值。

服务名、环境、区域、集群、namespace、部署版本以及其他属性，能帮助工程师从一个宽泛的症状走到具体的责任组件。

没有上下文，排障就变成了一场寻宝游戏。

### 3. 理解 cardinality

现代应用可以产生数量惊人的唯一 time series。

在 metrics 系统中，cardinality 指的是由 metric name 和 label 的组合所创建的唯一 time series 的数量。

像这些 label：

- User ID
- Request ID
- Session ID
- 完整 URL，尤其是带动态路径或查询参数的

如果使用不加考虑，会让 cardinality 急剧上升。

label 值的每一种唯一组合都可能创建出又一条 time series。当这些值频繁变化、或者实际上没有上界时，time series 的数量会迅速膨胀。

更有用的 metric label 通常包括：

- HTTP method
- HTTP status code
- 归一化后的路由或路径模板
- 服务名
- 区域
- 集群
- 环境

这些 label 帮助工程师过滤和聚合遥测，同时不会引入不必要的唯一标识符。

High cardinality 本身并不坏。例如在排查基础设施问题时，Kubernetes pod 名和容器 ID 可以很有用，尽管它们会引入额外的 series 和 churn。

> 💡 **译注**：churn 指 series 的「新陈代谢」——不断有新 series 出现、旧 series 消失。即使某一时刻的 series 总数不高，高 churn 也会让索引和缓存持续承压，所以它和「series 数量」是两个不同的成本维度。

> 💡 **译注**：cardinality 的成本不只是磁盘。每条 series 都要占内存里的索引条目、查询时要被遍历，所以 cardinality 爆炸通常先打爆内存和查询延迟，然后才体现为存储账单。定位手段一般是从 `/api/v1/status/tsdb` 看 label 的 series 基数排名。

重要的区别在于：这份细节提供的运维价值，是否足以抵得上它的成本。

工程师应当理解自己产生的遥测在存储、内存和性能上的含义。

**目标不是消灭 cardinality，而是让它成为有意的选择。**

### 4. 有意识地设计 retention

并非每个信号都需要相同的保留时长。

近期的高精度遥测对排查正在发生的事故可能很有价值，而更长周期的聚合 metrics 对容量规划和趋势分析更有用。

Retention 应当反映你实际会如何使用这些数据。

### 5. 让遥测可查询

收集了却无法高效搜索或查询的遥测，作用很有限。

在事故中，工程师需要快速拿到答案。

你的可观测性架构应当让下面这个转换变得可行：

**出问题了。**

到：

**我们应该看这里。**

### 6. 只对真正重要的症状告警

并非每个异常 metric 都需要一条告警。

一条有效的告警通常应当指向需要关注或采取行动的事情。

否则，团队最终会学会忽略这些噪音。

而被忽略的告警，就不太算是一条告警了。

## 好的可观测性是什么样子？

没有哪一种架构适用于所有组织。

一个五人的工程团队跑着几个服务，和一家跨多个区域运营数千节点的组织，需求完全不同。

但一套好的可观测性实践往往具备几个特征。

### 工程师能提出新问题

你不应该被迫在故障发生前预测出每一种未来的失败模式。

### 遥测包含有用的上下文

Metrics、logs 和 traces 应当含有足够的信息，帮助缩小调查范围。

### 可观测性基础设施保持可管理

你的可观测性系统不该变成团队花全部时间去观测的那个东西。

### 成本是可理解的

遥测体量可以增长得很快。团队应当清楚自己在收集什么、保留多久，以及这对基础设施和成本意味着什么。

### 工程师掌握自己遥测的控制权

开放标准和可互操作的工具，让架构随需求演进而调整变得更容易。

### 这门实践缩短了「理解所需的时间」

目标不是造出最多的仪表盘。

不是收集最多的 logs。

更绝对不是拿下「最大遥测账单」奖。

目标是帮助工程师理解他们的系统。

## VictoriaMetrics 处在什么位置

如果可观测性不是一个产品，那像 VictoriaMetrics 这样的公司处在什么位置？

在让这门实践成为可能的基础设施里。

而对 VictoriaMetrics 来说，这个故事始于一个扩展性问题。

在创立 VictoriaMetrics 之前，[联合创始人 Aliaksandr Valialkin 和 Roman Khavronenko 一起在广告技术行业工作](https://victoriametrics.com/blog/the-rise-of-open-source-time-series-databases/)，运营着每秒服务数百万请求的系统。他们的团队是 Prometheus 的早期采用者，并大量用它来监控那些系统。

Prometheus 一直工作得很好，直到他们需要存储和分析的 metrics 数据体量超出了其部署所能高效处理的范围。

那段经历促成了 VictoriaMetrics 的诞生：一个从零开始构建的 time series 数据库，专为高效存储与查询大体量 time series 数据（包括 high-cardinality 负载）而设计。

可扩展性至今仍是 VictoriaMetrics 设计的重要部分。单机版 VictoriaMetrics 可以随着资源增加做纵向扩展，而 VictoriaMetrics 集群版则可以[随着负载增长同时做纵向与横向扩展](https://docs.victoriametrics.com/victoriametrics/faq/)。

这并不意味着每个团队从第一天起就需要一套分布式可观测性架构。

Prometheus 可能正是某个团队起步所需要的东西。当遥测体量、retention 需求或基础设施增长时，存储和查询这些遥测的系统也需要随之成长。

今天，VictoriaMetrics 为工程师在可观测性实践中使用的遥测提供了专门构建的解决方案：

- **[VictoriaMetrics](https://victoriametrics.com/products/victoriametrics/)** 用于 metrics
- **[VictoriaLogs](https://victoriametrics.com/products/victorialogs/)** 用于 logs
- **[VictoriaTraces](https://victoriametrics.com/products/victoriatraces/)** 用于 traces

每一个都围绕其对应遥测信号的特性来设计，而不是把每一种遥测都当成同一种负载。

团队可以根据需要独立采用，并在需求增长时把它们一起使用。

VictoriaMetrics 也与更广泛的开源可观测性生态协作，包括 Prometheus、OpenTelemetry 和 Grafana 等技术。

一个使用 OpenTelemetry 的简化架构可能长这样：

```
Applications / Infrastructure
          |
          v
OpenTelemetry SDKs / Instrumentation
          |
          v
OpenTelemetry Collector
(receive, process, export)
          |
          +---- Metrics ---> VictoriaMetrics
          |
          +---- Logs -----> VictoriaLogs
          |
          +---- Traces ---> VictoriaTraces
```

用 OpenTelemetry SDK 插桩的应用可以生成遥测并导出到 OpenTelemetry Collector。

Collector 接收遥测，可以处理或转换它，再导出到合适的后端。

对于 metrics，兼容 Prometheus 的 scrape 和 remote write 提供了额外的采集与写入选项。并非每个部署都需要 OpenTelemetry Collector，确切的架构取决于负载。

不同的遥测信号有不同的特性和负载。

**为每种信号专门构建，为协同工作而设计（Purpose-built for every signal. Designed to work together.）**

但技术仍然只是等式的一部分。

VictoriaMetrics 帮助工程师高效地收集、存储和查询遥测。

工程师拿这些遥测做什么，才是可观测性这门实践。

## 可观测性不是买来的

人们很容易把可观测性变成一件关于工具的事。

用哪个数据库？

用哪个 collector？

用哪块仪表盘？

用哪种查询语言？

用哪家厂商？

这些决定很重要。

但它们不是可观测性存在的理由。

当生产环境在凌晨两点崩掉时，没人在意你买了多少个可观测性工具、建了多少块仪表盘。

他们在意的是能否回答：

**什么变了？**

**问题在哪里？**

**为什么会发生？**

**我们需要修什么？**

Metrics、logs 和 traces 提供不同侧面的证据。

OpenTelemetry 提供了生成和搬运其中大部分遥测的标准化方式。

可观测性工具帮助工程师收集、存储、查询和可视化它。

但 **可观测性是把这些证据转化为理解的那门实践。**

这才是值得记住的区别。

**可观测性不是买来的东西，而是练出来的能力。**

而最好的可观测性架构，是那种能在工程师需要的时候帮他们理解真正重要之事、同时自身又不会变成又一个待解决问题的架构。

## 延伸阅读

如果你想更深入，可以看看：

- **[OpenTelemetry with VictoriaMetrics](https://docs.victoriametrics.com/opentelemetry/)**：了解 OpenTelemetry 如何在各类遥测信号上与 VictoriaMetrics 配合。
- **[Full-Stack Observability with VictoriaMetrics in the OTel Demo](https://victoriametrics.com/blog/victoriametrics-full-stack-observability-otel-demo/)**：看 metrics、logs 和 traces 在一个分布式应用中如何协同工作。
- **[The Life of a Metric](https://victoriametrics.com/blog/the-life-of-a-metric/)**：跟随一条 metric 走完创建、写入、存储、查询和 retention 的全过程。
- **[VictoriaLogs 技术内容](https://docs.victoriametrics.com/victorialogs/articles/)**：探索日志数据如何被存储、查询和管理。
- [**VictoriaMetrics 可观测性博客**](https://victoriametrics.com/blog/categories/observability/)：覆盖可观测性、监控、OpenTelemetry、性能与真实架构的技术文章。

- [VictoriaMetrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [VictoriaLogs](https://victoriametrics.com/blog/tags/victorialogs/)
- [VictoriaTraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [OpenTelemetry](https://victoriametrics.com/blog/tags/opentelemetry/)
- [Monitoring](https://victoriametrics.com/blog/tags/monitoring/)

---

## 总结

**关键结论**

- p95 延迟超过 500 ms
- 一条 trace 可能显示某个请求从头到尾花了 1.8 秒——而其中 1.4 秒花在等待 payment 服务上
- 错误率在 14:32 上升了

**行文脉络**

- 什么是可观测性？
- 可观测性与监控
- Metrics、logs 和 traces：是遥测，不是可观测性
- Metrics、logs 和 traces 配合起来更好用
- OpenTelemetry 处在什么位置？
- 什么样的系统才算可观测？
- 好的可观测性是什么样子？
- VictoriaMetrics 处在什么位置

*（本段由正文结构与核心要点自动整理。）*
