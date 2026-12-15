# 推出 ClickStack Cloud：由 ClickHouse 驱动的无服务器可观测性

> 原文标题：Introducing ClickStack Cloud: Serverless observability powered by ClickHouse
> 原文链接：https://clickhouse.com/blog/clickstack-cloud-private-preview
> 发布日期：2026-06-03
> 原文作者：Mike Shi

---

## 核心要点

- **ClickStack Cloud** 进入 private preview：一个建在 ClickHouse 之上的全托管可观测性服务，目标是「想要 ClickHouse 的性能和成本，但不想运维底层基础设施」的团队。
- 接入方式极简：把 OpenTelemetry Collector 指向托管的 OTLP 端点（形如 `https://<service>.otel.us-east-2.aws.clickhouse.cloud:4318`），摄入、缓冲、扩缩容、存储、查询全部由平台接管。
- 摄入侧用**对象存储兜底的持久事件队列**吸收遥测的突发流量，再按流量模式与摄入压力弹性分配资源——用户不用再关心「要不要扩容 collector」。
- private preview 期间重点打磨两件事：**摄入与查询资源分离**（借助 ClickHouse Cloud 的存算分离），以及**按实际查询模式自动调优** ClickHouse（物化字段、主键、物化视图、索引）。
- 面向 agentic 负载的**专用查询算力**（dedicated query compute）在开发中，计划在 preview 结束后提供；定价尚未确定，官方称会在 preview 期内敲定。

## 导读

可观测性数据天然适合 ClickHouse，这件事在技术圈已经不需要再论证；真正没解决的是「谁来运维」。这篇文章宣布的 ClickStack Cloud 就是冲着这个问题去的：把 collector 指向一个端点，剩下的摄入、排队、扩缩容、建表、调索引全部收进平台。文章同时交代了两条主线：一是架构上的存算分离如何让写侧和读侧各自伸缩，二是 preview 期间正在做的自动调优——从查询模式里学出该物化哪些字段、该加什么索引。最后还划清了与 Managed ClickStack 的边界：要控制力就用后者，要省心就用前者。

---

今天，我们宣布 **ClickStack Cloud** 的 private preview——一个建在 ClickHouse 之上的开箱即用可观测性产品。

ClickStack Cloud 面向的是这样一类团队：他们想要 ClickHouse 在可观测性场景下的性能、规模和成本效率，但不想自己运维一套可观测性基础设施。

把 OpenTelemetry 数据发到一个托管 OTLP 端点，然后在 ClickStack UI 里探索日志、指标和 trace。团队可以直接开始排查遥测数据，而不必先管理 collector、估算基础设施规格、做扩缩容决策、设计 schema，或者先成为 ClickHouse 专家。

如果你想用 ClickHouse 做可观测性，ClickStack Cloud 被定位为默认路径：发送遥测数据、开始排查，底下的运维复杂度交给平台。

---

## 想试试 ClickStack Cloud？

如果你有兴趣试用 ClickStack Cloud，请报名参加 preview 计划。

[报名](https://clickhouse.com/cloud/clickstack-cloud-waitlist?loc=blog-cta-799-what-to-try-out-clickstack-cloud-sign-up&utm_blogctaid=799)

---

## 为什么要有 ClickStack Cloud {#why-clickstack-cloud}

可观测性数据与 ClickHouse 天然契合。

日志、指标和 trace 都是高吞吐、高基数、时间序列特征强烈的数据集。团队需要在原始事件上做检索、快速聚合、把更多数据留得更久，并把事故与系统乃至业务层面正在发生的事情关联起来。

ClickHouse 已经成为许多现代可观测性架构的底座，因为它能以远低于传统方案的成本，在海量遥测数据上提供快速查询。ClickStack 把这套能力带进了一个完整的可观测性体验：OpenTelemetry 原生的摄入，加上一个专门打造的 UI。

ClickStack Cloud 给团队提供了一条完全开箱即用的使用 ClickStack 的路径，由 ClickHouse Cloud 支撑，而无需自己运维底层的摄入、存储或查询基础设施。

## 发送 OpenTelemetry 数据，开始观测 {#send-opentelemetry-data-start-observing}

用 ClickStack Cloud，用户把 OpenTelemetry 数据发到一个托管端点。此后，ClickStack Cloud 在幕后负责摄入、缓冲、扩缩容、存储和查询服务。

实际上，开通新的 ClickStack Cloud 服务之后，配置可能就这么简单——把 OpenTelemetry Collector 指向 ClickStack Cloud 的摄入端点：

```yaml
exporters:
  otlphttp:
    endpoint: https://your_service.otel.us-east-2.aws.clickhouse.cloud:4318
    headers:
      authorization: ${CLICKSTACK_CLOUD_TOKEN}
```

数据一旦流动起来，用户就可以在 ClickStack UI 里查看自己的日志、指标和 trace，并自带集成鉴权与 RBAC。

团队于是可以只专注于理解和运维自己的生产系统，而不必去运维那套存储和查询遥测数据的系统。

## 完全托管的 OpenTelemetry 摄入层 {#a-fully-managed-ingestion-layer-for-opentelemetry}

目标是简单的用户体验，难点在于如何让它在幕后无缝扩展。

可观测性流量天生是突发式的。事故、发布、定时任务、用户行为以及新增埋点，都可能在短时间内改变遥测数据量。一个托管可观测性服务必须能吸收这些变化，而不是让用户去扩缩基础设施或排查摄入瓶颈。

这正是 ClickStack Cloud 托管摄入层要解决的问题。用户把遥测数据发到托管端点，ClickStack Cloud 负责服务背后的摄入路径：缓冲、扩缩容、存储，以及投递进 ClickHouse。

在内部，遥测数据先经过一个由对象存储兜底的持久事件队列缓冲，然后由一个可弹性伸缩的摄入层根据到达的流量模式和摄入压力分配资源。

![ClickStack Cloud 的摄入路径示意](https://clickhouse.com/uploads/ingestion_with_clickstack_cloud_d98564d804.png)

对用户来说，体验始终简单：把 OpenTelemetry 数据发给 ClickStack Cloud，剩下的从摄入到可查询遥测的整条路径由平台管理。

## private preview 期间我们在做什么 {#what-we-are-building-during-private-preview}

ClickStack Cloud 以托管摄入、无服务器查询体验，以及用于日志、指标和 trace 的 ClickStack UI 进入 private preview。

在 preview 期间，我们聚焦于两个对高吞吐可观测性负载真正重要的方向：把摄入与查询资源分开，以及根据团队的实际使用方式自动调优底层数据存储 ClickHouse。

可观测性系统承担着两份非常不同的工作：它需要持续摄入高吞吐的遥测数据，同时还要为看板、调查和临时分析提供快速交互式查询。这两类负载的伸缩方式并不相同。

ClickStack Cloud 建立在 ClickHouse Cloud 的架构之上，后者分离了计算与存储，因此写入侧基础设施可以独立于查询侧基础设施伸缩。在 private preview 期间，我们正在细化系统如何动态响应每个用户的负载特征，例如摄入压力、查询并发度和数据密度。

目标是让团队可以扩展自己的可观测性负载，而不必自己估算集群规格、拆分服务或调优基础设施。

## 面向可观测性负载的自动调优 {#automatic-tuning-for-observability-workloads}

可观测性负载会随着系统和团队的变化而演进，这意味着真正重要的数据形态可能很快改变。上个月还很少用的字段，这个月可能变成每张看板的核心；一个新服务又可能引入团队在日常调查中开始依赖的属性。

在 private preview 期间，我们正在开发能够从常见查询模式中学习、并随时间自动优化遥测数据的系统。计划中的自动调优方向包括：

* 物化（materialize）经常被查询的字段
* 依据常见过滤条件调整主键
* 为高频访问模式添加物化视图
* 为常见看板和调查添加索引

在 private preview 期间，我们会与设计伙伴和早期采用者一起，基于真实反馈和使用情况打磨这些系统。

![](https://clickhouse.com/uploads/clickstack_cloud_intro_may2026_image5_2d229af760.png)

意图很直接：把 ClickHouse 级别的性能带给可观测性用户，而不要求每个团队都去设计 schema、调索引或理解 ClickHouse 内部机制。

## 为 agentic 可观测性负载而构建 {#built-for-agentic-observability-workloads}

随着团队开始用 AI agent 做调试、可靠性和运维分析，可观测性系统需要支持的负载将与传统的看板大不相同。

看板通常以可预测的节奏运行一组已知查询。Agent 的行为不一样：它们可能发出大量探索性查询，在日志、指标和 trace 之间验证假设，在原始事件与聚合视图之间来回跳，并且不断检索，直到找到问题的源头。

这类负载与那些依赖应用层查询上限、预聚合、限流或固定并发上限来控制成本的可观测性平台并不匹配。

为了支持这类探索性负载，我们计划让用户为自己的遥测数据挂上**专用查询算力**，服务 agentic 及高吞吐分析负载。团队将不再受限于共享的查询容量，而是可以按需配置算力，直接在自己的遥测数据上跑密集分析。

![专用查询算力为 agentic 负载提供独立的查询容量](https://clickhouse.com/uploads/clickstack_cloud_intro_may2026_image3_8b7b2de915.png)

这给团队更多控制权：需要时可以拿到更多算力，与主要的交互式可观测性体验之间有更强的隔离，并且查询密集的 agentic 负载与服务它们的基础设施之间关系更清晰。

这项能力目前正在积极开发中，预计在 private preview 结束后可用。

{{< figure src="/images/posts/clickhouse/blog-0404-clickstack-cloud-private-preview/01-flow.svg" caption="ClickStack Cloud 的摄入路径：Collector 把 OTLP 数据发到托管端点，先入由对象存储兜底的持久队列，再由弹性摄入层按流量压力分配资源写入 ClickHouse。" >}}

> 💡 **译注**：为什么「持久事件队列 + 对象存储兜底」是托管摄入层的关键设计？可观测性流量的突发性来自事故本身——服务出问题时，恰恰是日志量、trace 量、报错量同时暴涨的时候。如果摄入路径只有内存缓冲，那么越需要数据的时候越容易丢数据，而丢失的正是定位根因最需要的那几分钟。把队列落到对象存储之后，摄入端可以先「接住」流量再把压力传导给下游，下游再临时扩容；代价是多一次对象存储往返带来的延迟，收益是突发期间不丢数据、且用户完全不需要感知到这次扩容。

## ClickStack Cloud 适合谁 {#who-clickstack-cloud-is-for}

ClickStack Cloud 面向的是想要 ClickHouse 驱动的可观测性、但不想直接运维可观测性基础设施的团队。

我们已有的 Managed ClickStack 产品仍然适合那些希望对 schema、摄入管道、负载隔离、schema 调优和算力规格保持直接控制的团队。对很多大规模用户来说，这种控制是必需的，也正是他们能实现业界领先成本效率的原因。

ClickStack Cloud 则为想要更开箱即用路径的团队设计：

- 把 OpenTelemetry 数据发给一个托管可观测性服务
- 不运维 ClickHouse 基础设施也能排查日志、指标和 trace
- 不必自己为摄入、存储和查询组件估算规格
- 让遥测数据与他们在 ClickHouse 上运行的其他分析负载保持在一起
- 把 ClickHouse 当作可观测性后端，但不需要成为 ClickHouse 运维者

如果你的团队想要 ClickHouse 在日志、指标和 trace 上的速度与效率，又不想管理底层基础设施，ClickStack Cloud 就是为你准备的。

![ClickStack Cloud 的产品全景](https://clickhouse.com/uploads/clickstack_cloud_intro_may2026_image1_9f330af200.png)

> ClickStack Cloud 的定价尚未最终确定，但我们的理念很明确：应当简单、可预测，并在规模化时保持成本效率。我们计划在接下来几个月的 private preview 阶段敲定定价。

{{< figure src="/images/posts/clickhouse/blog-0404-clickstack-cloud-private-preview/02-compare.svg" caption="两种托管形态的分工：Managed ClickStack 保留对 schema、管线和算力的直接控制，ClickStack Cloud 把运维复杂度收进平台，二者互补而非替代。" >}}

## 加入 private preview {#join-the-private-preview}

ClickStack Cloud 今天以 private preview 形式开放。

private preview 名额有限。如果你有兴趣使用 ClickStack Cloud，请报名[preview 计划](https://clickhouse.com/cloud/clickstack-cloud-waitlist)，并告诉我们你的可观测性负载情况。

我们在寻找这样的团队：愿意发送 OpenTelemetry 数据、在 ClickStack 里探索日志、指标和 trace，并对托管版 ClickStack Cloud 的体验给出反馈。

---

## 总结

- **定位是「默认路径」而非「又一个托管产品」**：ClickStack Cloud 把从 collector 到 schema 设计的每一步决策都收进平台，用户只剩「把端点配上」这一件事，换来的是上手速度，付出的是对 schema 和算力的直接控制权。
- **存算分离是自动扩缩的前提**：Metric/log/trace 的写入压力与查询压力并不同步增长，ClickHouse Cloud 的存算分离让两侧各自弹性伸缩，这是托管摄入层能「随流量分配资源」的架构基础。
- **自动调优解决的是「没人会调」这个真问题**：物化常用字段、按过滤条件调主键、加物化视图与索引，本质上是在把资深 ClickHouse 用户的调优手法变成基于查询模式统计的自动化决策；preview 阶段这套还在与设计伙伴共同打磨。
- **agentic 负载是新的容量模型**：agent 的探索式查询在数量和形态上都与看板不同，用查询上限或固定并发去卡成本会直接卡死调查过程，因此官方计划引入专用查询算力而非共享配额。
- **边界要看清**：ClickStack Cloud 是 preview、定价未定、专用查询算力未上线；需要精细控制负载隔离与成本的大规模团队，现阶段仍应选 Managed ClickStack。
