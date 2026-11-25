# Airbnb 如何用 OpenTelemetry 与 vmagent 构建高吞吐 metrics pipeline

> 原文标题：How Airbnb Built a High-Volume Metrics Pipeline with OpenTelemetry and vmagent
> 原文链接：https://victoriametrics.com/blog/how-airbnb-built-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent/
> 发布日期：2026-05-20

---


## 核心要点

- Airbnb 现在单套生产集群处理的量已超过每秒 1 亿个 sample
- 代码库很小（约 1 万行），因此容易理解和按需修改
- 他们把 vmagent 扩展到数百个聚合器 pod，写入量超过每秒 1 亿个 sample
- Vector 与 m3aggregator 也考虑过，但两者对其用例而言都过于复杂
- counter{service="search", region="us-east-1", host="node-7", instance="pod-a"} 10

## 导读

**摘要**：本文来看 Airbnb 从遗留 metrics 方案迁移到以 OpenTelemetry、OTLP、OpenTelemetry Collector 与 vmagent 为核心的现代可观测性 pipeline 的过程。文章解释 Airbnb 如何应对海量 pipeline metrics、在存储前削减 high cardinality 数据，以及如何用 streaming aggregation 让 OpenTelemetry metrics 更易扩展。文中还讨论了 telemetry pipeline 在高效路由、转换与聚合 metrics 中的作用，说明 vmagent 如何帮助团队处理高吞吐可观测性数据而不压垮后端系统。（全文分 6 个小节展开。）

---

我们一直知道 Airbnb 的工程是运行在完全不同的规模上的，[他们新的高吞吐 metrics pipeline](https://medium.com/airbnb-engineering/building-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent-c714d6910b45) 就是明证。这是一个罕见的故事——规模与效率齐头并进：他们用开源组件把可观测性栈现代化了，**同时**把成本降低了一个数量级。Airbnb 现在单套生产集群处理的量已超过每秒 1 亿个 sample。

在足够大的规模下，可观测性本身就成了一个值得研究的系统设计问题。本文将梳理 Airbnb 是如何走到这一步的、为什么聚合必不可少，以及 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 如何成为补齐最后一块拼图的那个组件。

## 从 StatsD 到 OpenTelemetry

Airbnb 之前的 metrics 栈由应用层的 StatsD 库、中间的私有 Veneur fork，以及 pipeline 末端的厂商后端组成。团队已经在自己的 Veneur fork 里实现了自定义聚合行为，以控制 metrics 的写入量与 cardinality。

Airbnb 团队希望切换到 OpenTelemetry Protocol（OTLP），因为它由 CNCF 支持、开源且厂商中立，与他们在用的基于 Prometheus 的存储和开放标准完全契合。迁移分阶段进行，先做采集侧（front-loading collection），优先让所有 metrics 都流入新 pipeline 以暴露瓶颈。

他们实现了双发射（dual-emitter）方案：遗留系统继续用 StatsD，新路径（paved path）用 OpenTelemetry Collector，之后接聚合 pipeline。这使 Airbnb 能以最小摩擦完成迁移并验证方案。

下图示意迁移期间的 dual-emitter 结构与新 pipeline：

```
  应用层                 采集层                    聚合层            存储
┌───────────────┐   ┌──────────────────────┐  ┌──────────────┐  ┌─────────┐
│ 遗留服务      │   │ StatsD library       │─▶│ 旧 Veneur    │─▶│ 厂商    │
│               │   │  （legacy 路径）     │  │   fork       │  │ 后端    │
└───────────────┘   └──────────────────────┘  └──────────────┘  └─────────┘
                                                      ▲ 逐步废弃
┌───────────────┐   ┌──────────────────────┐  ┌──────┴───────┐  ┌─────────┐
│ 新服务        │   │ OpenTelemetry SDK    │─▶│ OTel         │─▶│vmagent  │
│               │   │  → OTLP              │  │ Collector    │  │聚合 →   │
└───────────────┘   └──────────────────────┘  └──────────────┘  └─────────┘
                                                （paved path）   Prometheus
                                                                 风格存储
```

## 用 vmagent 替换 Veneur

存储前聚合是 Airbnb 可观测性栈的核心。没有聚合，`instance` 与 `hostname` 这类 label 会压垮后端。他们此前依赖私下维护的 Veneur fork 来聚合那些不太相关的 label。

那在新可观测性栈里该怎么最好地聚合 metrics？他们分析并否决了若干开源方案：

- 维护 Veneur 本身已是持续负担，而且为了支持 Prometheus 的协议与数据模型还得重写它，只会更糟。
- Prometheus recording rules 是另一个选项，但这与目的相悖——规则一般需要先写入原始 series，而这正是 Airbnb 决定不做的事。
- Vector 与 m3aggregator 也考虑过，但两者对其用例而言都过于复杂。

最终，Airbnb 选择了 VictoriaMetrics 的 vmagent。用团队的话说：

[vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 支持 Prometheus metrics 的 [streaming aggregation](https://docs.victoriametrics.com/victoriametrics/stream-aggregation)，支持分片从而可水平扩展。文档极为友好、易于上手。代码库很小（约 1 万行），因此容易理解和按需修改。

## 什么是 Streaming Aggregation？

[Streaming aggregation](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/) 在 sample 流经 pipeline 时即时处理它们。它不会把每条原始 time series 都写入存储，而是为每条聚合规则在内存中维护一小份状态，随着新 sample 到来更新状态，并在配置的间隔结束时把聚合结果 flush 到后端。

streaming aggregation 之所以存在，是因为 high cardinality 在存储、内存与 CPU 上都很昂贵。借助 streaming aggregation，我们**有意**接受较低的保真度，剥离不太重要的 label 而保留主要信号。例如，若对计数器按 `without: [instance]` 聚合，vmagent 可以把 sample 合并起来，去掉 `instance` label，同时以聚合形式保留数值。

与 [relabeling](https://docs.victoriametrics.com/victoriametrics/relabeling/) 不同——后者也能丢弃 label 甚至整条 series——聚合可以把多条输入 series 汇聚成一条有意义的输出 series。

> 💡 **译注**：这是理解本方案的关键。`relabeling` 只能「删」或「留」——丢弃 `instance` label 只能让 10 条 series 变成 10 条 label 更少的 series，数值不会相加。而 `stream aggregation` 会真正把同一聚合窗口内、聚合键相同的多个 sample **合并计算**（`sum`、`count`、`max`、`histogram_bucket` 等 output function），10 条 series 收敛为 1 条。因此前者降低「维度」，后者降低「series 数量」。Airbnb 需要的正是后者：先把 `instance`/`host` 的基数在写入前压掉，后端才不会过载。

代价是，我们不再能执行细粒度查询，例如「每个 instance 各处理了多少请求」或「pod-A 这个 instance 处理了多少请求」；但我们仍可回答更高层的问题，例如「总共处理了多少请求」。换句话说，我们失去了按 instance 的可见性，却保留了总请求数——而这往往才是最重要的信息。

聚合有多种选择。streaming aggregation 支持多种[输出函数](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/configuration/#aggregation-outputs)，因此我们可以根据 metric 类型和希望保留的结果来决定 sample 如何合并。

streaming aggregation 由[单机版 VictoriaMetrics](https://docs.victoriametrics.com/victoriametrics/single-server-victoriametrics/) 与 [vmagent](https://docs.victoriametrics.com/victoriametrics/vmagent/) 支持。在 vmagent 中通过 `-streamAggr.config` 命令行 flag 启用，该 flag 应指向一个 [stream aggregation 配置文件](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/configuration/#stream-aggregation-config)。

## Airbnb 的聚合 pipeline

Airbnb 把聚合 pipeline 拆成两层 vmagent。第一层是无状态的路由器，按「除被聚合掉的 label 之外的所有 label」做分片。第二层是有状态的聚合器，负责跟踪并聚合它观察到的 series。

假设有两个 sample 进入聚合 pipeline：

- `counter{service="search", region="us-east-1", host="node-7", instance="pod-a"} 10`
- `counter{service="search", region="us-east-1", host="node-1", instance="pod-f"} 12`

在这个例子中，`service` 与 `region` 是他们想保留的 label，因为它们描述了有用的维度；而 `instance` 与 `host` 可以被聚合掉以降低 cardinality。

负责分片的 vmagent 通过 `-remoteWrite.shardByURL.ignoreLabels=instance,host` 配置，把 `instance` 与 `host` 从分片键中排除。这保证了具有相同 `service` 与 `region` 的 metrics 会被一致地路由到同一个聚合器，从而确保结果正确。

在分片时忽略特定 label 的想法，源自 [Eugene Ma 的提案（#5938）](https://github.com/VictoriaMetrics/VictoriaMetrics/pull/5938#issuecomment-2018470324)，当时他正在开发 Airbnb 的新 pipeline。

聚合完成后，pipeline 会把总量输出为一条 time series：

- `counter{service="search", region="us-east-1"} 22`

下图示意两层 vmagent 的聚合链路与分片键的作用：

```
   原始 sample（高基数）              第 1 层                第 2 层         输出
┌──────────────────────────────┐  ┌────────────────┐  ┌──────────────┐  ┌────────┐
│ counter{service="search",    │  │ 无状态 router  │  │ 有状态       │  │counter │
│   region="us-east-1",        │─▶│ shard by:      │─▶│ aggregator   │─▶│{service│
│   host="node-7",             │  │  除 instance、 │  │ sum by       │  │,region}│
│   instance="pod-a"} 10       │  │  host 外的     │  │ (service,    │  │  22    │
├──────────────────────────────┤  │  全部 label    │  │  region)     │  └────────┘
│ counter{service="search",    │  │                │  │              │
│   region="us-east-1",        │─▶│ 同一 (service, │─▶│ 内存状态：   │
│   host="node-1",             │  │ region) 必落   │  │ 10 + 12 = 22 │
│   instance="pod-f"} 12       │  │ 同一聚合器     │  │              │
└──────────────────────────────┘  └────────────────┘  └──────────────┘
          │                                                  │
          └── instance/host 在此被丢弃 ←────────────────────┘
                        （10 条 series → 1 条 series）
```

Airbnb 需要在 vmagent 中实现若干定制，才能让它在聚合 pipeline 中工作。这些改动的细节可以阅读以下文章：

- The Airbnb Tech Blog：[Building a high-volume metrics pipeline with OpenTelemetry and vmagent](https://medium.com/airbnb-engineering/building-a-high-volume-metrics-pipeline-with-opentelemetry-and-vmagent-c714d6910b45)
- InfoQ：[Airbnb Migrates High-Volume Metrics Pipeline to OpenTelemetry](https://www.infoq.com/news/2026/04/airbnd-opentelemetry-vmagent/)

有意思的是，这些改动实现起来都很直接，因为 vmagent 小而简单、易于推理。借助他们的 vmagent fork，Airbnb 达成了用单套生产集群聚合 metrics 的目标。他们把 vmagent 扩展到数百个聚合器 pod，写入量超过每秒 1 亿个 sample。

## 结语

Airbnb 的实践提醒我们：中间那一层选对了，一切都会不同。vmagent 被选中，不是因为它最炫，而是因为开源、简单、可靠、高效，并且最契合他们的处境。对 VictoriaMetrics 团队而言，得知 vmagent 能在 Airbnb 从「以厂商为中心」的可观测性方案走向开放的现代规模化平台的过程中扮演如此重要的角色，我们非常振奋。

*特别感谢 Airbnb 高级软件工程师 [Eugene Ma](https://www.linkedin.com/in/maeugene/) 的贡献，以及分享其可观测性栈迁移的细节。*

## 常见问题

### 什么是 OTLP？

OTLP，即 OpenTelemetry Protocol，是 OpenTelemetry 用于在 collector、服务与后端之间传输遥测数据的标准协议。Airbnb 在向开放、厂商中立的可观测性 pipeline 迁移时采用了 OTLP，帮助团队摆脱较为封闭的 metrics 采集路径。

### Airbnb 如何使用 OpenTelemetry Collector？

Airbnb 把 OpenTelemetry Collector 作为 metrics 采集的新「paved path」，同时在迁移期间维持 dual-emitter 结构。这让遗留的 StatsD 系统可以继续运行，而新的 OpenTelemetry metrics 则流经更新后的 pipeline，帮助 Airbnb 以更小的摩擦验证新架构。

### 什么是 pipeline metrics？

pipeline metrics 指在到达后端之前，流经采集、路由、聚合与存储 pipeline 的 metrics。在 Airbnb 的场景中，pipeline metrics 必须以极高的吞吐处理，因此存储前聚合至关重要。若不聚合，`instance` 与 `hostname` 这类 label 会产生过多 cardinality，压垮后端。

### vmagent 如何帮助高吞吐 telemetry pipeline？

在 VictoriaMetrics，我们打造 vmagent 以支持高效的 metrics 采集、路由与处理。在 Airbnb 的高吞吐 telemetry pipeline 中，vmagent 被用于 streaming aggregation，即 sample 流经 pipeline 时即时处理。这让团队能在存储前降低 cardinality，同时保留最有用的聚合信号。

### 为什么 streaming aggregation 对规模化的 OpenTelemetry metrics 很重要？

streaming aggregation 对规模化的 OpenTelemetry metrics 很重要，因为 high cardinality label 会迅速推高存储、内存与 CPU 用量。借助 vmagent，不太重要的 label 可以在数据到达存储之前被聚合掉。这在减轻后端压力的同时保留了有用的高层信号，例如按 service 或 region 的总请求数。

---

## 总结

**关键结论**

- Airbnb 现在单套生产集群处理的量已超过每秒 1 亿个 sample
- 代码库很小（约 1 万行），因此容易理解和按需修改
- 他们把 vmagent 扩展到数百个聚合器 pod，写入量超过每秒 1 亿个 sample

**行文脉络**

- 从 StatsD 到 OpenTelemetry
- 用 vmagent 替换 Veneur
- 什么是 Streaming Aggregation？
- Airbnb 的聚合 pipeline
- 结语
- 常见问题

*（本段由正文结构与核心要点自动整理。）*
