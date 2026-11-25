# 向 OpenTelemetry Collector Contrib 贡献 Unroll Processor

> 原文标题：Contributing the Unroll Processor to the OpenTelemetry Collector Contrib
> 原文链接：https://opentelemetry.io/blog/2025/contrib-unroll-processor/
> 发布日期：文中未注明

---

## 核心要点

- 它于 2025 年 1 月首次发布并被客户使用，此后一直在生产环境中运行
- 1. 在 Collector 之外预处理日志——如果你能插入逻辑的话
- 2. 试图让 OTTL/transform 做它从未被设计来做的事情
- 这正是我们想要介入和提供帮助的地方
- 在生产环境中运行数月后，我希望通过 上游化 unroll processor 来提供帮助，让 OpenTelemetry 社区可以从共享的解决方案中受益

## 导读

在 OpenTelemetry Collector 中展开打包日志（unrolling bundled logs）的想法最初并不是以 processor 的形式开始的。（全文分 5 个小节展开。）

---

我所说的"展开"，是指将一条包含多个逻辑事件的日志记录——例如，一个包含十条日志条目的 JSON 数组——展开为十条独立的日志记录，每条事件一条。这样你就可以处理单独的日志条目，而不是打包的负载。

当 Collector SIG 最初讨论如何处理在单个 body 中包含多个逻辑事件（如 JSON 数组）的日志时，第一直觉是用
[transform processor 中的 OTTL（OpenTelemetry Transform Language）函数](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/41791)
来解决。

乍一看这对我很有道理。OTTL 功能强大、灵活，可以处理记录级别的转换。但我们发现了更深层次的挑战。transform processor 很难在迭代过程中添加新的日志记录。它可以变更和过滤现有数据，但把一条记录展开为多条并不是它作为单个 processor 所能轻易完成的。

这正是我们想要介入和提供帮助的地方。今年一月，我帮助在我们的 OpenTelemetry Collector 发行版中开发了一个专门的 unroll processor，主要是因为我们的客户群遇到了这些问题。

unroll processor 以干净、确定性的方式展开打包记录。在生产环境中运行数月后，我希望通过
[上游化](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/42491)
unroll processor 来提供帮助，让 OpenTelemetry 社区可以从共享的解决方案中受益。

让我解释一下 unroll processor 是什么、它如何工作、它如何帮助你，以及我们如何帮助向
[上游](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/42500)
Contrib 发行版贡献的。

## 为什么需要展开？

核心问题很简单：某些来源在一条日志记录中传递多个事件。你希望处理干净的、单独的日志条目。

在 unroll 之前，你有两个选择：

1. 在 Collector 之外预处理日志——如果你能插入逻辑的话。
2. 试图让 OTTL/transform 做它从未被设计来做的事情。

事实证明，这两种方法都不是解决此问题的正确途径。

## unroll processor 做什么

unroll processor 接收一个类似列表的日志 body，如 JSON 数组，并将其展开为每个元素一条日志记录，同时保留时间戳以及 resource 和 log 属性。

> 💡 **译注**：“上游化（upstreaming）”指把某个厂商先在自己 Collector 发行版里做出来的组件，按社区流程贡献回 opentelemetry-collector-contrib 主仓库。之所以值得费这个劲：留在自家发行版里，代码只有本公司维护、只有自家客户帮着测，每次跟上上游 API 变更还要 rebase 一遍；进了 contrib 之后有社区 review、CI 和兼容性测试兜底，组件也才可能被别人的 pipeline 用起来。

如果你的输入是一个 JSON 数组中的十个对象，你会得到十条独立的日志记录。每条日志记录都会保留其元数据，并准备好进行转换、过滤、归约等任何你想要的操作。

它简单、可预测，且在生产中安全。

## 为什么决定不使用 OTTL？

我们对此进行了深入探索。

从纸面上看，使用 transform + OTTL 组合来解决似乎更简单。一旦深入其中，我们遇到了一个核心限制：OTTL 无法在迭代期间安全地添加新记录。试图在循环中生成新条目会导致跳过记录、不可靠的语句执行以及脆弱的行为。

transform 和 filter processor 非常适合变更和抑制。但展开是一项不同的职责。它需要自己的语义、生命周期和保证。

unroll processor 将添加记录的关注点从转换逻辑中干净地分离出来，并以一种既可组合又可预测的方式运行。

我帮助开发了 unroll processor 的第一个版本，在 Bindplane 的 OpenTelemetry Collector 发行版中。它于 2025 年 1 月首次发布并被客户使用，此后一直在生产环境中运行。

我见过客户在以下场景中使用它：

- VPC 日志
- CloudWatch 接收管道
- Windows + 端点日志
- 打包的 Collector 遥测

我们观察到即使在真实生产负载下，issue 数量也非常少，特别是当日志信号的初始 receiver 或来源与格式无关时。这让我们有信心将该组件上游化。

## 如何配置 unroll processor

在你需要展开打包日志负载的任何位置，把 unroll processor 放入管道中。以下是一个最小配置示例：

```yaml
processors:
  unroll:
service:
  pipelines:
    logs:
      receivers: [otlp]
      processors: [..., unroll, ...]
      exporters: [logging]
```

## 常见的 unroll 模式

unroll processor 仅在 `log.body` 是可迭代列表（例如，正确的 JSON 数组）时执行工作。但在真实世界的管道中，日志记录并不总是结构如此整洁。有时需要额外的预处理，将原始日志负载转换为 unroll processor 可以操作的格式。

### 示例：单条日志记录中的多个 JSON 对象

考虑一种情况，多个 JSON 对象被连接成一条日志记录，如下所示：

```json
{"@timestamp":"2025-09-19T02:20:17.920Z", "log.level": "INFO", "message":"initialized", "ecs.version": "1.2.0","service.name":"ES_ECS","event.dataset":"elasticsearch.server","process.thread.name":"main","log.logger":"org.elasticsearch.node.Node","elasticsearch.node.name":"es-test-3","elasticsearch.cluster.name":"elasticsearch"},{"type": "server", "timestamp": "2025-09-18T20:44:01,838-04:00", "level": "INFO", "component": "o.e.n.Node", "cluster.name": "elasticsearch", "node.name": "es-test", "message": "initialized" }
```

以下是如何使用 `transform` processor 后跟 `unroll` 进行预处理：

```yaml
receivers: ...

processors:
  transform:
    error_mode: ignore
    log_statements:
      - context: log
        statements:
          - set(body, Split(body, "\"},"))
  unroll: {}
exporters: ...

services:
  pipelines:
    logs:
      receivers: [...]
      processors: [transform, unroll]
      exporters: [...]
```

此 transform 语句使用 `Split` 通过 `"},"` 分隔符将 body 分成块，产生一个类似列表的 body，unroll processor 可以展开它。

## 总结

此功能源于一个简单的需求：让 Collector 更通用，能够展开日志记录。

我们尝试了 OTTL 路线，意识到它不容易实现，于是上游化了一个专门构建、经过生产测试且易于使用的 unroll processor。结果是只需一个小的配置变更，就能解决大量真实世界的遥测接收问题。

我们目前不打算向 OTTL 添加记录展开功能。展开改变了数据流的基数（cardinality），可能需要不同的生命周期和正确性保证，这就是为什么专用 processor 是当前合适的选择。保持职责分离让 OTTL 专注于转换现有日志记录，而 unroll processor 负责展开。

unroll processor 现已在官方
[OpenTelemetry Collector Contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/unrollprocessor?from_branch=main)
中可用。请随时创建 issue 并在你的日志管道中测试它。
