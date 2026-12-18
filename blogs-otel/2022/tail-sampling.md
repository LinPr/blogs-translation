# 用 OpenTelemetry 实现 Tail Sampling：为什么有用、怎么做、以及需要考虑什么

> 原文标题：Tail Sampling with OpenTelemetry: Why it's useful, how to do it, and what to consider
> 原文链接：<https://opentelemetry.io/blog/2022/tail-sampling/>
> 发布日期：文中未注明

---

## 核心要点

- 尾部采样（Tail Sampling）是一种在分布式追踪中控制数据量和成本的技术，通过在请求完成后基于特定条件决定是否保留 trace，而非在请求开始时盲目采样
- 降低成本：减少云服务商或供应商的数据存储和导出费用
- 优势：只保留感兴趣的 trace，降低成本
- 聚焦关键追踪：例如只关注特定用户属性的 trace
- 过滤噪音：例如过滤掉健康检查请求

## 导读

尾部采样（tail sampling）有助于在识别分布式系统问题的同时节省可观测性成本。在这篇文章中，你将学习如何使用 OpenTelemetry Collector 实现尾部采样。我还会分享一些在制定采样策略时需要考虑的通用问题，以及 OpenTelemetry 特有的问题。（全文分 5 个小节展开。）

---

## 什么是采样，为什么要采样？

在分布式追踪（distributed tracing）中，你观察请求在分布式系统中从一个服务流转到另一个服务的过程。它非常实用，原因有很多，比如理解服务之间的连接关系、诊断延迟问题等等。如果你对分布式追踪还不熟悉，请务必阅读关于分布式追踪与采样的文章。

然而，如果你的大多数请求都是成功的 200 响应、且没有延迟或错误，你真的需要所有这些数据吗？关键在于——你并不总是需要海量数据才能找到正确的洞察。_你只需要正确的数据采样。_

![示意图：并非所有数据都需要被追踪，数据采样就足够了。](<https://opentelemetry.io/blog/2022/tail-sampling/traces-venn-diagram.png)

采样的核心思想是控制发送到可观测性后端的 span 数量，从而降低接入（ingest）成本。不同组织有各自不同的理由，不仅是_为什么_要采样，还包括_采样什么_。你可能会想自定义采样策略来：

- **管理成本**：如果导出并存储所有 span，可能会因云厂商或供应商产生高额费用。
- **聚焦感兴趣的 trace**：例如，前端团队可能只想看到带有特定用户属性的 trace。
- **过滤噪声**：例如，过滤掉健康检查（health check）。

## 什么是尾部采样？

尾部采样是指在请求中_所有 span 完成之后_再做出是否采样某条 trace 的决策。这与头部采样（head-based sampling）相反——头部采样在请求_开始_、根 span 开始处理时就做出决策。尾部采样让你能够基于特定条件过滤 trace，这是头部采样无法做到的。

> 💡 **译注**：
> - **Head Sampling（头部采样）**：在请求入口（根 span 开始时）就做出采样决策，一旦决定不采样，后续所有 span 都不会被记录。优点是简单、低开销；缺点是无法基于请求结果（如是否出错、耗时多少）来决策。
> - **Tail Sampling（尾部采样）**：等整条 trace 的所有 span 都产生后再做决策，可以基于整条 trace 的特征（错误状态、总延迟、特定属性等）来决定是否保留。代价是需要缓存 span、延迟导出，且对 Collector 的内存/计算要求更高。

![示意图：span 从根 span 产生。span 完成后，tail sampling processor 做出采样决策。](<https://opentelemetry.io/blog/2022/tail-sampling/tail-sampling-process.png)

尾部采样让你只看到感兴趣的 trace。由于只导出预先确定的一小部分 trace，你还能降低数据接入与存储成本。例如，作为应用开发者，我可能只关心带有错误或延迟的 trace，以便调试。

下图示意头部采样与尾部采样决策时机的对比：

```
   头部采样 (Head Sampling)              尾部采样 (Tail Sampling)
   ┌─────────────┐                       ┌─────────────┐
   │  请求开始    │                       │  请求开始    │
   └──────┬──────┘                       └──────┬──────┘
          │ 决策(采样/不采样)                    │ 收集所有 span
          ▼                                    ▼
   ┌─────────────┐                       ┌─────────────┐
   │  仅按入口     │                       │  缓存整条     │
   │  规则采样     │                       │  trace 的 span│
   └─────────────┘                       └──────┬──────┘
                                                │ 等所有 span 完成
                                                ▼
                                         ┌─────────────┐
                                         │ 按策略决策    │
                                         │ (错误/延迟等)│
                                         └─────────────┘
```

## 如何在 OpenTelemetry Collector 中实现尾部采样

要在 OpenTelemetry 中使用尾部采样，你需要实现一个名为 [tail sampling processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/processor/tailsamplingprocessor?from_branch=main) 的组件。该组件根据你可选择和定义的一组策略对 trace 进行采样。**首先，为确保你捕获了所有 span，请在 SDK 中使用默认采样器或 AlwaysOn 采样器。**

现在，我们来看一个 tail sampling processor 的示例配置，它位于 collector 配置文件的 `processors` 段：

```yaml
processors:
  tail_sampling:
    decision_wait: 10s
    num_traces: 100
    expected_new_traces_per_sec: 10
    policies:
      [
        {
          name: errors-policy,
          type: status_code,
          status_code: { status_codes: [ERROR] },
        },
        {
          name: randomized-policy,
          type: probabilistic,
          probabilistic: { sampling_percentage: 25 },
        },
      ]
```

- `tail_sampling` 是你用来实现尾部采样的 processor 名称。
- 前三行是可选的配置项：
  - `decision_wait`：从一条 trace 的第一个 span 创建到做出采样决策之间等待的时间（秒）。默认 30 秒。
  - `num_traces`：保存在内存中的 trace 数量。默认 50,000。
  - `expected_new_traces_per_sec`：预期的新 trace 数量，用于分配数据结构。默认 0。
- `policies`：定义采样策略的地方。没有默认值，且这是该 processor 配置中唯一必填的部分。本例中定义了两条策略：
  - `status_code`，命名为 `errors-policy`，本例将过滤状态码为 `ERROR` 的 trace。
  - `probabilistic`，命名为 `randomized-policy`。除了过滤所有出错的 trace 外，还会对未出错的 trace 进行 25% 的随机采样。

下图是你实施此示例配置后，在后端可能看到的结果示意。

![示意图：既对出错的 trace 采样，也对随机选取的 trace 采样。](<https://opentelemetry.io/blog/2022/tail-sampling/backend-visual-errors-and-random.png)

右侧的蓝点和矩形表示采样决策发生在一条 trace 的末尾，即给定请求的所有 span 完成之时。绿点代表被采样的 span，灰点代表未被采样的 span，红点代表检测到错误的 span。使用此配置，你将获得所有出错的 trace，以及按我们配置的比例对其他 trace 的随机采样。

如果你只想基于某个特定过滤条件（如错误）进行采样，可以移除 probabilistic 策略。但保留对其他 trace 的随机采样有助于发现其他问题，并让你更全面地了解软件的性能与行为。以下是只定义 status_code 策略时看到的结果。

![示意图：仅基于错误的尾部采样示例，不包含随机 trace。](<https://opentelemetry.io/blog/2022/tail-sampling/backend-visual-errors-only.png)

你还可以灵活地添加其他策略。以下是几个示例：

- `always_sample`：采样所有 trace。
- `latency`：基于 trace 的持续时间采样。例如，你可以采样所有耗时超过 5 秒的 trace。
- `string_attribute`：基于字符串属性值采样，支持精确匹配和正则表达式匹配。例如，你可以基于特定的自定义属性值进行采样。

## 尾部采样的潜在问题

- **成本可能不可预测**：虽然采样通常有助于管理数据接入与存储成本，但偶尔会出现活动高峰。例如，如果你按延迟采样 trace，而遇到严重的网络拥塞，你的追踪方案将导出大量存在延迟问题的 trace，从而在该时期内导致意外的成本激增。不过，这也是尾部采样存在的意义——让我们能快速看到这类问题并采取行动。
- **性能**：如果在本地存储遥测数据，你需要在采样决策完成前存储 span。如果存储在本地，会消耗应用资源；否则会消耗额外的网络带宽。
- **确定合适的策略**：虽然你不一定需要海量数据就能得到正确的洞察，但你确实需要正确的采样，而找到合适的采样策略可能具有挑战性。你需要问很多问题，例如：一个健康请求的基线是什么样的？你能为尾部采样分配多少资源？否则，你可能无意中过滤掉本可揭示系统问题的请求，或者消耗比预期更多的资源。
- **设置尾部采样的等待周期**：尾部采样的另一个挑战是很难预测一条 trace 何时才算真正完成。由于 trace 本质上是一个 span 图，子 span 引用其父 span，任何时刻都可能新增 span。为解决这一问题，你可以在做出采样决策前设定一个可接受的等待时长。这里的假设是 trace 应该在配置的周期内完成，但这意味着你可能会丢失在该时间窗口之外完成的有趣 span，从而导致 trace 碎片化。trace 碎片化是指 span 缺失，可能在可观测性上产生盲区。

> 💡 **译注**：**trace 碎片化（fragmented traces）**：一条完整的 trace 由多个 span 组成，父 span 与子 span 通过引用关系构成一张图。若某些 span 因超时被丢弃、或因负载均衡被路由到不同 Collector 实例而无法聚合，后端看到的就是“断片”的 trace，缺失部分会形成可观测性盲区。

## OpenTelemetry 的局限性

还有一些与 OpenTelemetry 相关的局限性需要考虑。注意，其中一些局限性也适用于任何由客户端承载的尾部采样方案，而不仅仅是 OpenTelemetry。

首先，你必须部署一个 collector。虽然 collector 在集中化配置和处理数据方面非常实用，但它也是你系统中需要实施和维护的又一部分。此外，要让尾部采样工作，**某条特定 trace 的所有 span 必须在同一个 collector 中被处理**，这带来了可扩展性挑战。

对于简单部署，一个 collector 就够了，也不需要负载均衡。但是，内存中保持的请求越多，所需内存就越多，你还需要额外的处理和计算能力来检查每个 span 属性。**随着系统增长，单个 collector 无法承担全部工作，这意味着你必须考虑你的 [collector 部署模式](https://www.youtube.com/watch?v=WhRrwSHDBFs) 和负载均衡。**

由于单个 collector 不够用，你必须采用双层部署，将 collector 以 agent-collector 配置部署。你还需要每个 collector 对其接收的 trace 有完整视图。这意味着所有具有相同 trace ID 的 span 必须到达同一个 collector 实例，否则会产生碎片化 trace。如果你运行多个带 tail sampling processor 的 agent/collector 实例，可以使用 [load-balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/8d0362c4a63f6b4e6f106f007977b6d75e4bd272/exporter/loadbalancingexporter/README.md?from_branch=main)。该 exporter 确保所有具有相同 trace ID 的 span 最终到达同一个 agent/collector。但实施该 exporter 可能带来额外开销，比如配置工作。

另一个需要考虑的局限是：OpenTelemetry 不会传播能让后端重新加权计数的元数据——例如 P95、P99 和事件总数——因此**你只能看到采样数据的测量结果，而不是_所有_数据的准确测量**。假设你配置采样器保留 25% 的 trace。如果后端不知道它只在 25% 的数据上运作，它产生的任何测量都会不准确。一个解决方法是在 span 上附加元数据，告知后端采样率是多少，让后端能够准确测量某段时间内的总 span 数等指标。Sampling SIG 正在研究这一概念。

> 💡 **译注**：在没有采样率元数据的情况下，后端看到的"QPS""P99"等只是采样后子集的统计，不能直接代表全局真实值；若要还原全局量级，需要后端知道采样比例并据此做权重放大（re-weight）。

最后，由于 OpenTelemetry 仍是一个不断演进的项目，许多组件在积极开发中，包括 tail sampling processor 和 collector。对于 tail sampling processor，目前 [collector-contrib 仓库](https://github.com/open-telemetry/opentelemetry-collector-contrib)中有一个[开放 issue](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/1797) 讨论其未来方向，核心是将其替换为若干独立的 processor，以使事件链定义清晰、易于理解。社区正在努力弄清的主要问题之一是：使用独立 processor 进行尾部采样是否比单个 tail sampling processor 性能更好。需要强调的是，任何发布都会提供向后兼容方案。对于 collector，监控 collector 的选项有限，而这对于故障排查至关重要。更多信息见 [Collector 故障排查](https://opentelemetry.io/docs/collector/troubleshooting/)。

_本文的一个版本最初发布于 New Relic 博客（[原文链接](https://newrelic.com/blog/best-practices/open-telemetry-tail-sampling)）。_

---

## 总结

**关键结论**

- 尾部采样（Tail Sampling）是一种在分布式追踪中控制数据量和成本的技术，通过在请求完成后基于特定条件决定是否保留 trace，而非在请求开始时盲目采样
- 降低成本：减少云服务商或供应商的数据存储和导出费用
- 优势：只保留感兴趣的 trace，降低成本

**行文脉络**

- 什么是采样，为什么要采样？
- 什么是尾部采样？
- 如何在 OpenTelemetry Collector 中实现尾部采样
- 尾部采样的潜在问题
- OpenTelemetry 的局限性

*（本段由正文结构与核心要点自动整理。）*
