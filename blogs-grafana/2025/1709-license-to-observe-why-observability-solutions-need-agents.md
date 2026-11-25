# 观测许可：为什么可观测性方案需要一个 agent

> 原文标题：License to observe: Why observability solutions need agents
> 原文链接：https://grafana.com/blog/license-to-observe-why-observability-solutions-need-agents/
> 发布日期：2025-03-28

---


## 核心要点

- 对 Trace 采样（例如：只保留成功请求中 10% 的 Trace）
- 尽管 OpenTelemetry 在成为可观测性数据主流标准方面取得了长足进展，但仍有大量互相竞争的协议与 SDK 有各自的合理用例
- 然而用这种直连方式，更换数据库就意味着应用开发者必须改造每个应用，才能有效与新后端通信
- 如果你希望遥测中包含"应用运行在哪里"的信息，就得自己实现
- 增加/删除/修改属性（例如：这个数据点来自节点 XYZ）

## 导读

*注：本文原始版本已于 2025 年 2 月 24 日[发表在 ;login:](https://www.usenix.org/publications/loginonline/license-observe) 上。*（全文分 7 个小节展开。）

---

在设计日志、指标、Trace、profile 等可观测性数据的流转架构时，你大概已经注意到：大多数方案都要求你部署一个 agent 或 collector。可以理解，你可能会犹豫——只是为了把数据送进自己选的存储系统，就又得多部署一个应用。多数情况下，目标架构大致像这样：

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这虽然说明了 collector 出现在哪里，却没有解释它为什么一开始就必要。难道不能直接把数据发给存储吗？我们来看看。

## 直接发送！

直接把应用的遥测数据发送到数据库是最简单的模式。它让开发者能快速试验新配置与 SDK，而且不需要额外基础设施——听起来没什么可挑剔的？

嗯，有几件事需要考虑。第一个问题是厂商锁定。尽管 [OpenTelemetry](https://opentelemetry.io/) 在成为可观测性数据主流标准方面取得了长足进展，但仍有大量互相竞争的协议与 SDK 有各自的合理用例。然而用这种直连方式，更换数据库就意味着应用开发者必须改造每个应用，才能有效与新后端通信。重新配置遥测端点将需要重新部署应用。想轮转凭证？那也得重启。如果存储后端挂了，这又是你要处理的另一个边界情况。

另一个缺点是富化（enrichment）能力受限。如果你希望遥测中包含"应用运行在哪里"的信息，就得自己实现。这要么意味着增加冗余的配置字段，要么意味着把可能敏感的调度 API 暴露给应用——这可是攻击者在你的系统里横向移动的绝佳途径。

## 让存储来拉取遥测

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-2.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这种方式主要基于 [Prometheus](https://prometheus.io/)。如果你用过 Prometheus，就知道它如何把数据流方向颠倒过来：不是你把遥测数据发给 Prometheus，而是 Prometheus 从你的应用抓取（scrape）指标。这让切换后端变得容易，因为应用无需了解任何具体细节。由于数据库需要知道应用运行在哪里，这也是用"应用如何部署"的信息来富化指标的好办法。

但拉取遥测并非银弹。富化通常只限于对服务发现值做简单映射；更重要的是，这种模式高度针对指标。视应用性质而定，实例可能存活时间太短——比如 function-as-a-service 调用或批处理作业——抓取器根本来不及发现它们。

## 两全其美

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-3.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

在应用与存储之间加一个 collector 或 agent，这个组件就可以拉取或接收数据、对它做富化，然后发往数据库。它还让应用与存储后端彻底解耦，从而可以无缝切换或重配而不停机。

本文聚焦 OpenTelemetry Collector 的各个发行版。上游的 [opentelemetry-collector](https://github.com/open-telemetry/opentelemetry-collector) 非常精简，只包含少量组件，但它设计为可扩展。这让用户与厂商能够以特定的组件与配置集合构建自己的版本。尽管各家的特性集可能不同，本文所述的一般原则对所有变体都成立。

## Collector 做什么？

Collector 的活动可以概括为：接收 → 处理 → 导出。

```
              Collector 的三段式结构

   应用/目标                      Collector                    存储后端
  ┌──────────┐                 ┌────────────────┐            ┌──────────┐
  │  push    │───OTLP─────────▶│                │            │          │
  │  push    │───OTLP─────────▶│   receiver     │            │  Loki    │
  └──────────┘                 │      │         │            │  Mimir   │
  ┌──────────┐   scrape        │      ▼         │            │  Tempo   │
  │  pull    │◀────────────────│   processor    │            │  Pyroscope│
  │ (metrics)│                 │  (batch/enrich)│            └──────────┘
  └──────────┘                 │      │         │                 ▲
                               │      ▼         │                 │
                               │   exporter     │─────OTLP────────┘
                               └────────────────┘
```

在接收端，collector 指定监听哪些端点、或抓取哪些应用，由此把 pull 与 push 两种方式结合起来。数据被交给处理阶段，在那里可以进一步精炼、转换或聚合。之后，数据被打包并通过 exporter 发送出去。

看一个 OpenTelemetry Collector 配置文件的例子，这个结构非常明确：

```
receivers:
  otlp:
    protocols:
    grpc:
    http:
processors:
  batch:
exporters:
  otlp:
    endpoint: storage:4317
service:
  pipelines:
    traces:
        receivers: [otlp]
        processors: [batch]
        exporters: [otlp]
```

[Grafana Alloy](https://grafana.com/docs/alloy?pg=license-to-observe-why-observability-solutions-need-agents&plcmt=in-text)——我们开源的 OpenTelemetry Collector 发行版，内置 Prometheus pipeline 并支持指标、日志、Trace 与 profile——遵循同样的原则，但使用不同的语法，侧重于通过连接对象来构建 pipeline。

### Receivers

乍看之下 receiver 很无趣，因为只是让它接收数据的话，没什么可配置的。不过这并非唯一的配置方式。许多 collector 也能从其它系统里提取数据。如果你在 Prometheus 生态里待过一段时间，对 exporter 这个概念可能不陌生。它们是小型应用，负责与某个系统对话，并以 Prometheus 能理解的方式导出指标。这里要注意的是，collector 往往原生支持直接获取这些数据。看看 [opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver)，你会发现主机指标、Redis、GitHub 等等的 receiver！

Grafana Alloy 也提供了[许多不同的 receiver](https://grafana.com/docs/alloy/latest/reference/components/?pg=license-to-observe-why-observability-solutions-need-agents&plcmt=in-text)，并让它们无缝协作。它内嵌了 [Grafana Beyla](https://grafana.com/oss/beyla-ebpf/?pg=license-to-observe-why-observability-solutions-need-agents&plcmt=in-text) 的一个版本，从而借助 eBPF 实现简化的自动插桩。当你无法获取底层应用源码、却仍想看到相关遥测数据时，这尤其有用。

### Processors

数据被接收之后，collector 可以运行各种 processor 来富化、过滤或操纵数据。常见用例包括：

- 增加/删除/修改属性（例如：这个数据点来自节点 XYZ）
- 从日志中脱敏敏感信息（例如：把日志里的 IP 地址替换为粗略的地理区域）
- 从 Trace 或日志生成指标（例如：把日志频次转成请求速率）
- 对 Trace 采样（例如：只保留成功请求中 10% 的 Trace）
- 基于属性路由（例如：按团队把数据发往不同存储）

路由到不同 exporter 是实现多租户的核心方法。视发出数据的应用而定，数据可以被发往不同存储后端或不同位置。

Processor 还可以通过批量写、以及把 receiver 与 exporter 分离来切分写路径，从而改善性能与延迟。

### Exporters

现在一切处理完毕，数据仍需以某种方式到达后端存储。与 receiver 类似，这里支持许多不同的方案与协议。在这一层加入认证信息，开发者就不必操心如何正确认证，只要把数据发给 collector 即可。如果你需要轮转凭证，这尤其有用——你更愿意重新部署所有应用，还是只重新部署 collector？在评估新方案时，还可以把数据同时导出到多个位置。

## 如何部署 collector

collector 的功能讲完了，接下来看如何部署。视你想采集的数据、服务架构与安全要求而定，不同的部署方式可能更合适。

### 单实例 collector

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-4.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

把 collector 部署为单实例服务是最简单的做法。视规模与隔离要求，你可以为每个团队、namespace、集群或区域部署一个实例。多个应用可以向同一个 collector 发送数据，并统一应用同一套处理 pipeline。这样很早就实现了标准化，同时仍保留应用开发者侧的灵活性。

### Collector sidecar

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-5.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

为每个应用配一个单一用途的 collector 作为 sidecar，在处理遗留应用时很常见。例如，如果应用把日志写到磁盘上的某个文件，与应用并行的 collector sidecar 就可以监听该文件，并以 [OpenTelemetry protocol（OTLP）](https://opentelemetry.io/docs/specs/otel/protocol/)格式把日志发给下游另一个 collector。另一个例子是：应用在一个不该被应用上下文之外的系统访问的端点上暴露指标。若 collector 处于同一执行上下文中，这个端点就可以对外部系统保持关闭，同时仍能提取指标。

sidecar 模式的另一个用途是作为一种简单的扩容方式。当超出单个 collector 的能力上限时，为每个应用拉起一个独立实例有助于缓解共享实例的资源压力。这些早期层可以提前完成过滤与处理，降低下一层 collector 的系统需求。

当你为所有应用铺开 collector sidecar 时，可以考虑 [Grafana Cloud 中的 Fleet Management](https://grafana.com/blog/2024/11/20/easily-control-observability-collectors-at-scale-with-fleet-management-in-grafana-cloud/?pg=license-to-observe-why-observability-solutions-need-agents&plcmt=in-text) 这类方案，帮助你管理 collector 舰队并保持配置一致。

### 节点级 collector

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-6.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

与 sidecar 模式类似，为每个节点部署一个 collector 也有助于扩展。这在日志场景中很常用。单个节点级 collector 抓取节点上所有日志文件与来源，并把数据发往存储。在需要最小化发出应用与接收端之间延迟时，这种部署方式也很有用——在 function-as-a-service 环境里，这可能带来巨大差别。

由于节点级 collector 能够基于属性把数据发往不同端点，这种方法甚至可以用于多个团队共享同一底层节点的场景。

## 扩容

多数情况下，collector 单副本就够了。如果超出这个规模，有几种扩容方式。

### 基于 push 的信号

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-7.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

使用 push 型信号时，最简单的扩容方式是对发往 collector 的请求做负载均衡。但要记住，这个架构仍不完美：在服务层分发负载，仍可能导致单个 producer 压垮某个特定 collector。

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-8.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这个问题的解法是：部署一个能感知 gRPC 的负载均衡器，或者再加一层 collector 并使用 [load-balancing exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/loadbalancingexporter/README.md)。

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-9.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

### 基于 pull 的信号

对 pull 型信号来说，扩容需要把目标在多个 collector 之间切分。这对日志与 Trace 同样适用。对于日志，通常每个节点部署一个 collector 就够了，但采用 sidecar 模式也是可行做法。

扩容 pull 型指标时，需要告诉 collector 实例该抓取哪些目标。在 Kubernetes 生态中，[target allocator](https://github.com/open-telemetry/opentelemetry-operator/blob/main/cmd/otel-allocator/README.md) 负责这件事。它是一个额外组件，负责发现端点并把它们分配给一组 collector。

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-10.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

使用 Grafana Alloy，可以在不用 target allocator 的情况下扩容 pull 型指标。Alloy 支持把多个 collector 聚成集群，从而动态切分目标。这也可以在 Kubernetes 之外使用。

![](https://grafana.com/media/blog/2025/03/license-to-observe/license-to-observe-11.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

你可以在[集群（clustering）文档](https://grafana.com/docs/alloy/latest/get-started/clustering/?pg=license-to-observe-why-observability-solutions-need-agents&plcmt=in-text)中了解更多。

## 实施 collector 的最佳实践

可以看到，搭建一条有效的遥测 pipeline 有很多不同方式。这种灵活性的代价，是你得自己想清楚到底要什么。为了稍微对冲这一点，我留给你几条设计遥测流时可用的建议。

### 分离遥测类型

并非所有遥测都是等同的。一个应用可能产生成千上万条日志，却只暴露几个指标。Trace 也是如此。这也意味着不同信号的扩展方式不同。好消息是，你不必为所有东西只定一种部署架构！一个好的起点可以是：每个节点一个 collector 负责日志，同时按团队或应用额外部署 collector 负责 Trace 和/或指标。

### 串联 collector

你可能已经注意到，有些模式里多个 collector 依次串联。这让你能在栈的多个层之间分离关注点，得到更小、更易消化的配置。当你需要集中式可观测性存储、但又要从需求各异的多个团队摄取数据时，这尤其有用。每一层都可以增加或移除信息。

### 保持一致

是的，collector 支持很多协议。但这仍然不意味着你该把所有可用协议都用上。早早地在单一协议上标准化，就免去了转换的需要，也让谈论流转中的数据时有了共同术语。理想情况下，你只在最后把数据发往存储后端时才需要转换。转换工作得还算不错，但会带来额外开销与复杂性，因为并非每种映射都是干净的。

### 尽早插桩

从第一天就考虑可观测性。从头构建一个良好插桩的应用，比给一个已有应用嫁接各种库要容易得多。显然这不适用于"现代化改造既有应用"的任务，但从一开始就为可观测性做规划，会在调试时帮到未来的你。

起步时，优先关注 Trace。尤其对 Web 应用而言，Trace 能让你非常细致地观察应用，而且之后还可以转换为日志或指标（在存储层转换，或者直接在 collector 里转换！）。

---

下图对比了三种数据流拓扑在"解耦、富化、故障边界"三个维度上的差别：

```
   ① 直连存储                ② 存储拉取（Prometheus 风格）
   ┌────────┐                ┌────────┐        scrape      ┌────────┐
   │  app   │────OTLP───────▶│  app   │◀───────────────────│ 存储   │
   │        │       ▲        │(expose)│                    │(Prom)  │
   └────────┘       │        └────────┘                    └────────┘
              换后端=重部署      换后端=改 target 配置
              凭证轮转=重启      短命实例/批任务 抓不到

   ③ 中间加 collector（推荐）
   ┌────────┐   push/scrape   ┌──────────────┐   OTLP   ┌────────┐
   │  app   │────────────────▶│  collector   │─────────▶│ 存储   │
   └────────┘                 │ recv→proc→exp│          └────────┘
        ▲                     └──────────────┘                │
        │                            │ 富化/采样/路由          │
        └── 应用与后端彻底解耦 ────────┴── 凭证只改这里 ◀───────┘
```

> 💡 **译注**：collector 的三个阶段在 OpenTelemetry 里对应三种组件类型：**receiver**（接收/抓取）、**processor**（富化/过滤/采样/批量）、**exporter**（发送）。把这三种按信号（traces/metrics/logs/profiles）串起来就构成一条 **pipeline**，写在配置的 `service.pipelines` 下。另外，Grafana Alloy 的配置语法并非 YAML，而是用 `component "type" "label" { ... }` 声明对象、再用 `forward_to` 之类的参数把它们连成图，这也是文中说它"侧重通过连接对象构建 pipeline"的含义。

---

## 总结

**关键结论**

- 对 Trace 采样（例如：只保留成功请求中 10% 的 Trace）
- 尽管 OpenTelemetry 在成为可观测性数据主流标准方面取得了长足进展，但仍有大量互相竞争的协议与 SDK 有各自的合理用例
- 然而用这种直连方式，更换数据库就意味着应用开发者必须改造每个应用，才能有效与新后端通信

**行文脉络**

- 直接发送！
- 让存储来拉取遥测
- 两全其美
- Collector 做什么？
- 如何部署 collector
- 扩容
- 实施 collector 的最佳实践

*（本段由正文结构与核心要点自动整理。）*
