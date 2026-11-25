# 全面了解 Span 事件：它们是什么，以及如何查询

> 原文标题：All about span events: what they are and how to query them
> 原文链接：https://grafana.com/blog/all-about-span-events-what-they-are-and-how-to-query-them/
> 发布日期：2024-08-16

---


## 核心要点

- 从两个事件的时间戳可以看出，这次数据库操作大约耗时 60ms
- 该事件成为一个 Span 的一部分，而该 Span 又属于一条完整的 Trace，从而让你能追踪到导致错误的确切流程与动作顺序
- Span 帮助构建你服务的结构层级，而 Span 事件可以提供更深层次的粒度，帮你更快调试应用并保持最优性能
- 既然我们理解了 Span 事件的收益，下面是一些把事件引入追踪策略的方式，帮你从追踪数据中获得更有价值的洞察
- 在最新迭代中，我们增加了对 event 作用域的支持，让 Tempo 用户可以查询 Span 事件

## 导读

如果你已经熟悉分布式追踪，就知道 Span 是 Trace 的构建块。但你是否忽略了 [Span 事件](https://opentelemetry.io/docs/concepts/signals/traces/#span-events)能为你带来什么？（全文分 3 个小节展开。）

---

首先，你可能需要先被唤醒一次：Span 事件到底是什么。Span 代表 Trace 中的一个工作或操作单元，而**Span 事件是 Span 持续时间内的一个独特时间点**。Span 帮助构建你服务的结构层级，而 Span 事件可以提供更深层次的粒度，帮你更快调试应用并保持最优性能。

为什么用 Span 事件，而不是干脆加更多 Span 或 Span 属性？你当然总可以加更多 Span，但 Span 事件要轻量得多，不会显著增大 Trace 的体积。Span 属性同样轻量，但它们无法携带时间戳——而这正是事件真正发光的地方。

本篇博文将介绍：什么时候该添加 Span 事件以获得不同洞察，以及如何在 Grafana Cloud Traces 中用 TraceQL 查询 Span 事件。

## 什么时候添加 Span 事件

既然我们理解了 Span 事件的收益，下面是一些把事件引入追踪策略的方式，帮你从追踪数据中获得更有价值的洞察。

### 错误追踪

说实话：一切运行顺畅时，人们通常不会去看仪表盘、日志或 Trace。但当出现告警说某个 Pod 因为一个被多个服务、多个入口点共享的函数报错而反复崩溃重启（crashloop）时，关注的人就多起来了。

传统日志虽然能捕获错误，但有时缺少帮你彻底追查问题所需的上下文。而用追踪，你可以记录一个[异常事件（exception event）](https://opentelemetry.io/docs/specs/otel/trace/exceptions/)。该事件成为一个 Span 的一部分，而该 Span 又属于一条完整的 Trace，从而让你能追踪到导致错误的确切流程与动作顺序。

### 性能监控

使用 Span 事件的一大好处是它们能捕获精确时间戳。这让我们可以度量 Span 内特定步骤的性能。

举例来说，如果某个请求耗时超出预期，我们可以把所有中间步骤记录为 Span 事件。我们可以追踪与外部服务建立连接的时间、获取读锁的时间，甚至执行数据库查询的时间。这些详细信息能帮我们精准判断延迟是来自网络延迟、数据锁问题，还是需要优化数据库查询。

### 带采样的结构化日志

与 Span 属性不同，Span 事件可以被看作结构化日志。相比传统日志，使用 Span 事件的一个优势是：由于它们属于一条 Trace，我们很容易跟随执行流程。

另一个常被忽视的好处是，追踪拥有比日志更丰富的采样能力。假设你想监控一个在多个入口点执行的函数的输入与输出。但在这个场景中你并不需要所有入口点的信息，你只需要知道一两个特定入口点的情况。用追踪，我们可以控制不同入口点的[头部采样（head sampling）](https://opentelemetry.io/docs/concepts/sampling/#head-sampling)率，从而按我们需要的比例隔离出想要的入口点数据。

## 如何用 TraceQL 查询 Span 事件

[TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 的早期版本——这门为在 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 中选择 Trace 而设计的查询语言，同时也驱动着 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt)——引入了作用域（scope）的概念，支持 span、resource 与 trace 三种作用域。在最新迭代中，我们增加了对 event 作用域的支持，让 Tempo 用户可以查询 Span 事件。更具体地说，TraceQL 现在支持 Span 事件的名称与属性。

*说明：该新特性目前在 Grafana Cloud Traces 中可用，并将很快在下一个 Grafana Tempo OSS 版本中提供，我们会很快公布。*

### 事件名称

要按事件名称查询，只需使用 `event:name` 语法。下面是查询「存在至少一个 `name` 值为 `updated database` 的事件」的 spanset 的示例：

```traceql
{ event:name = "updated database" }
```

该查询返回了这条匹配的 Trace，其中有一个 Span 带有一个名称匹配 `updated database` 的事件。点击该 span id，我们就能看到该事件的更多信息。

在这里我们可以看到，这个 Span 里实际上有两个事件。一个事件名是 `updating database`，另一个是 `updated database`——也就是我们搜索的那个。从两个事件的时间戳可以看出，这次数据库操作大约耗时 60ms。

### 事件属性

要按事件属性查询，只需使用 `event.` 语法。下面是一个查询名为 `exception.message` 的事件属性键、值部分匹配 `index out of range` 的示例：

```traceql
{ event.exception.message =~ ".*index out of range.*" }
```

这里我们找到了一条匹配的 Trace，其 Span 含有这样一个事件：属性 `exception.message` 部分匹配 `index out of range`。点击对应的 span id，我们就能看到该 Trace 的详细视图。

打开 Trace 视图后，我们可以看到一直发生到该错误为止的步骤顺序。

## 进一步了解 Span 事件与 TraceQL

把 Span 事件纳入你的追踪策略，能帮你改进调试与应用性能。它们在不使 Trace 体积膨胀的前提下增加了一层额外的粒度。此外，相比传统日志，追踪提供更丰富的采样能力，让你可以选择性地捕获 Span 事件中的相关数据。凭借 TraceQL 的最新更新，你现在可以查询这些事件，以帮助监控性能并排查问题。那你还等什么呢？

想进一步了解追踪与 TraceQL，请观看我们的点播网络研讨会「[Getting started with tracing and Grafana Tempo](https://grafana.com/go/webinar/getting-started-with-tracing-and-grafana-tempo/?pg=all-about-span-events-what-they-are-and-how-to-query-them&plcmt=in-text)」。

你也可以在 [Grafana Labs 社区 Slack 频道](https://grafana.slack.com/archives/C01D981PEE5)联系 Grafana Tempo 团队，或在 [GitHub](https://github.com/grafana/tempo) 上找到 Grafana Tempo。

\*上手追踪与 TraceQL 最简单的方式是用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！

下图示意 Span、Span 事件与 Span 属性在数据结构上的区别：

```
  Trace（一条完整请求链路）
   │
   ├── Span A: HTTP GET /api/orders        [start=0ms ── end=200ms]
   │     │
   │     │  属性（attribute）：只有键值，没有时间戳
   │     │    http.method = "GET"
   │     │    http.status_code = 200
   │     │
   │     │  事件（event）：带名称 + 时间戳 + 属性
   │     │    ● 0ms    name="request received"
   │     │    ● 12ms   name="updated database"
   │     │    ● 72ms   name="cache warmed"
   │     ▼
   │   └── Span B: SELECT * FROM orders     [12ms ── 72ms]
   │
   └── Span C: ...

  三者对比：
  ┌──────────────┬──────────┬──────────┬─────────────────────┐
  │              │ 有层次   │ 有时间戳 │ 体积成本            │
  ├──────────────┼──────────┼──────────┼─────────────────────┤
  │ 新增 Span    │ 是       │ 是       │ 高（一条 span 记录）│
  │ Span 属性    │ 否       │ 否       │ 低                  │
  │ Span 事件    │ 否       │ 是       │ 低                  │
  └──────────────┴──────────┴──────────┴─────────────────────┘
                     ▲
        需要「某个时刻发生了什么」→ 用事件
        需要「整体结构/调用关系」  → 用 Span

  TraceQL 作用域（scope）演进：
  ┌──────────┬──────────┬──────────┐
  │  span    │ resource │  trace   │
  └──────────┴──────────┴──────────┘
       ＋ 新增 ──▶ ┌──────────────────────────┐
                  │ event                    │
                  │  event:name   → 事件名   │
                  │  event.<attr> → 事件属性 │
                  └──────────────────────────┘
```

> 💡 **译注**：Span 事件最容易被误用的地方在文中的「性能监控」小节——它适合记录**离散的、少量的关键时刻**（取锁、建连、发查询），而不是替代指标。如果每个操作都塞一个事件，Trace 体积的优势就没了，退化回「加更多 Span」的问题。另一个值得强调的区别是：事件的属性可以用 `event.<attr>` 查询，但它和 Span 属性是**不同命名空间**——`exception.message` 若挂在事件上要用 `event.exception.message`，写成不带前缀的 `exception.message` 是查不到的，这是 TraceQL 里最常见的踩坑点。

---

## 总结

**关键结论**

- 从两个事件的时间戳可以看出，这次数据库操作大约耗时 60ms
- 该事件成为一个 Span 的一部分，而该 Span 又属于一条完整的 Trace，从而让你能追踪到导致错误的确切流程与动作顺序
- Span 帮助构建你服务的结构层级，而 Span 事件可以提供更深层次的粒度，帮你更快调试应用并保持最优性能

**行文脉络**

- 什么时候添加 Span 事件
- 如何用 TraceQL 查询 Span 事件
- 进一步了解 Span 事件与 TraceQL

*（本段由正文结构与核心要点自动整理。）*
