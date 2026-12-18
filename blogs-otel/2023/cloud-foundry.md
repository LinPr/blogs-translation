# 经验报告：在 Cloud Foundry 中采用 OpenTelemetry 指标

> 原文标题：Experience Report: Adopting OpenTelemetry for Metrics in Cloud Foundry
> 原文链接：<https://opentelemetry.io/blog/2023/cloud-foundry/>
> 发布日期：2023 年

---

## 核心要点

- Cloud Foundry 是一个大型多租户 PaaS 平台，运行着数千个应用和数十万个容器
- 团队面临的核心问题是如何可扩展地从数百个虚拟机和数千个容器中导出指标，并支持平台工程团队自由选择监控工具，而非强制单一方案
- 集成过程仅需约 200 行 Go 代码将 Cloud Foundry 的自定义格式转换为 OTLP
- 传统的 Firehose API 存在性能瓶颈和高集成门槛（需为每个工具编写 Nozzle），促使团队寻求替代方案
- 未来计划扩展到 logs 和 traces，并最终用单个 OTel Collector 替代整个 agent 套件

## 导读

<a role="button" href="/blog/2023/integrations/" class="ot-integration-badge" title="Click to learn more" data-bs-toggle="tooltip" data-bs-title="Click to learn more"> <span class="ot-integration-badge__text">OTel integration!</span> <span class="ot-integration-badge__info"> <i class="fa-solid fa-circle-info"></i> </span> </a>（全文分 6 个小节展开。）

---

<a role="button"
  href="/blog/2023/integrations/"
  class="ot-integration-badge"
  title="Click to learn more"
  data-bs-toggle="tooltip" data-bs-title="Click to learn more">
  <span class="ot-integration-badge__text">OTel integration!</span>
  <span class="ot-integration-badge__info">
    <i class="fa-solid fa-circle-info"></i>
  </span>
</a>


[Cloud Foundry](https://www.cloudfoundry.org/) 最近集成了 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) 用于指标导出，在此过程中我们学到了很多。我们对这项集成目前所提供的功能以及它为我们开启的诸多可能性感到兴奋。

## 我们的诉求

Cloud Foundry 是一个大型多租户平台即服务（PaaS），用于运行 12-factor 应用。Cloud Foundry 平台工程团队通常运行 4 到 8 个 Cloud Foundry 部署，承载数千个应用和数十万个容器。Cloud Foundry 用户众多，我们在指标方面的目标是让平台工程团队能够与自己选择的监控工具集成，而不是强制规定单一方案。

> 💡 **译注**：12-factor 应用是一种构建 SaaS 应用的方法论，强调日志、配置、依赖等方面的最佳实践。

历史上，添加新监控工具支持是通过我们自有的 Firehose API 实现的，这需要为每个工具编写一个新的"Nozzle"，入门门槛很高。Firehose API 在处理大量日志和指标时也被发现存在固有的性能限制。面对不可扩展的 API 和不可扩展的集成方式，我们开始寻找替代 Cloud Foundry 指标导出方案。

我们希望找到一种可扩展的方式，从数百台 VM 和数千个容器导出指标，没有瓶颈或单点故障。我们还希望有一个真正的社区来支持平台工程团队可能想用的各种监控工具，这样我们就可以不再自己编写和维护自定义集成。

```
┌──────────────────────────────────────────────────────┐
│                  Cloud Foundry 部署                    │
│                                                       │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐               │
│  │   VM 1   │  │   VM 2   │  │  VM N   │  ...          │
│  │┌───────┐│  │┌───────┐│  │┌───────┐│               │
│  ││ 容器×N ││  ││ 容器×N ││  ││ 容器×N ││               │
│  │└───┬───┘│  │└───┬───┘│  │└───┬───┘│               │
│  │     │    │  │     │    │  │     │    │               │
│  │┌────▼───┐│  │┌────▼───┐│  │┌────▼───┐│               │
│  ││Forwarder││  ││Forwarder││  ││Forwarder││               │
│  ││ Agent  ││  ││ Agent  ││  ││ Agent  ││               │
│  │└────┬───┘│  │└────┬───┘│  │└────┬───┘│               │
│  │      │   │  │      │   │  │      │   │               │
│  │┌─────▼──┐│  │┌─────▼──┐│  │┌─────▼──┐│               │
│  ││OTel    ││  ││OTel    ││  ││OTel    ││               │
│  ││Collector││ ││Collector││ ││Collector││               │
│  │└─────┬──┘│  │└─────┬──┘│  │└─────┬──┘│               │
│  └───────┼───┘  └───────┼───┘  └───────┼───┘               │
└──────────┼──────────────┼──────────────┼───────────────────┘
           │              │              │
           └──────────────┴──────────────┘
                          │ OTLP
                          ▼
                 ┌────────────────────┐
                 │   监控后端           │
                 │ Prometheus / OTLP  │
                 │   兼容工具           │
                 └────────────────────┘
```

## 我们评估了什么

我们很容易就达成一致：在每个 VM 上添加一个 agent，直接将指标发送到监控工具。在 Cloud Foundry 内部，我们已经看到这种方法对日志导出效果很好，消除了瓶颈和单点故障。

我们评估了几种流行的指标导出方案。除了 OpenTelemetry，我们还认真考察了 [Fluent Bit](https://fluentbit.io/) 和 [Telegraf](https://www.influxdata.com/time-series-platform/telegraf/)。

对于每种方案，我们都从以下几个维度进行考察：

- 灵活性：可以发送到多少种监控工具？
- 性能：CPU 和内存使用效率如何？
- 社区：社区活跃度如何？使用什么语言/工具？
- 部署：能否作为 BOSH job 部署并在 Cloud Foundry 部署的约束下工作？能否热重载配置？

> 💡 **译注**：BOSH 是 Cloud Foundry 项目中的部署与生命周期管理工具，用于在大规模 VM 集群上编排软件的部署与升级。

## 为什么选择 OpenTelemetry

当我们考察 Fluent Bit 时，发现它是用 C 语言编写的，这可能带来一些性能优势，但我们主要使用 Go。我们很早就排除了 Fluent Bit，因为我们对其代码库的贡献能力有限，这让我们担心未来会受限。

然后我们更认真地考察了 Telegraf 和 OpenTelemetry。两者都用 Go 编写，这方面没问题。我们选择 OpenTelemetry 的主要原因是可以自定义构建流程：OpenTelemetry 允许我们[构建一个 Collector](https://opentelemetry.io/docs/collector/extend/ocb/)，包含我们自己精选的组件和社区组件。

此外，在考察 OpenTelemetry 时，我们发现许多[工具](https://opentelemetry.io/ecosystem/integrations/)和[厂商](https://opentelemetry.io/ecosystem/vendors/)正在添加对 [OpenTelemetry Protocol](https://opentelemetry.io/docs/specs/otlp/)（OTLP）的原生支持。这让我们有信心将 OpenTelemetry Collector 作为 OTLP 的广泛采用的一等实现。

我们[在一份 RFC 中提议将 OpenTelemetry Collector 加入 Cloud Foundry](https://github.com/cloudfoundry/community/blob/0365df129e52ae7b784957a5569b16b7e133f97e/toc/rfc/rfc-0018-aggregate-metric-egress-with-opentelemetry-collector.md)，并征求了社区反馈。该 RFC 于 2023 年 7 月 7 日被接受，我们随即开始工作。

## 我们如何将 OpenTelemetry 与现有指标系统集成

在 Cloud Foundry 中，我们有一套负责转发日志和指标的 agent。前端是一个"Forwarder Agent"，它接受我们自定义格式的日志和指标，并将它们多路复用到其他 agent。

我们在 agent 中添加了将指标转换为 OTLP 并转发到 OpenTelemetry Collector 的支持。这只需[约 200 行 Go 代码](https://github.com/cloudfoundry/loggregator-agent-release/blob/1fd275fe85d6190bac73dc1195007cc8726c1871/src/pkg/otelcolclient/otelcolclient.go#L108-L153)，其中很多行只是闭合花括号。在编写这些代码时，我们需要考虑如何将现有数据模型转换为 OpenTelemetry 的 protobuf 数据模型。我们发现 OpenTelemetry 已经考虑了我们过去遇到的许多边界情况，以及许多我们尚未遇到的情况。我们希望有朝一日能学会有效地使用 [Scopes](https://opentelemetry.io/docs/concepts/instrumentation-scope/) 和 [Resources](https://opentelemetry.io/docs/concepts/resources/)。

> 💡 **译注**：Resource 是 OpenTelemetry 中描述遥测数据来源的实体（如服务名、主机名、云厂商等），Instrumentation Scope 则描述插桩的来源（如某个库的名称和版本）。

我们的实现运行良好，不过我们发现 OpenTelemetry Collector 使用了大量 CPU。我们一开始做了最简单的事——每个 gRPC 请求只发送一个指标。当我们[添加了批处理](https://github.com/cloudfoundry/loggregator-agent-release/pull/396)后，Collector 的资源利用率大幅下降。

## 这对 Cloud Foundry 平台工程团队意味着什么

平台工程团队现在可以[在部署 Cloud Foundry 时选择性地提供 OpenTelemetry Collector exporter 配置](https://github.com/cloudfoundry/cf-deployment/blob/fcde539a81a6b091a25d06992e16bb2fb641a329/operations/experimental/add-otel-collector.yml)。部署中的每台 VM 都会运行一个 Collector，使用该配置将指标转发到指定的监控工具。

我们从小处着手，目前仅支持 OTLP 和 Prometheus exporter。不过，我们期待听到平台工程团队还想使用哪些额外的 exporter，并将它们加入我们的 OpenTelemetry Collector 发行版。

## 下一步

当我们开始这项工作时，我们完全聚焦于指标。未来有明确的路径将 logs 作为 OpenTelemetry Collector 集成的另一种支持信号类型加入。我们尚未在 Cloud Foundry 中将 traces 作为内置信号支持，但我们对 traces 可能为平台组件和平台上运行的应用带来的可能性感到兴奋。

我们当前的 OpenTelemetry Collector 集成提供了我们所谓的"聚合出口"（aggregate drains），导出由平台或平台上运行的应用生成的信号。我们还希望提供"应用出口"（application drains），仅将单个应用的信号导出到应用团队选择的监控工具。这涉及复杂的路由以及频繁创建和移除 exporter，可能需要新的 OpenTelemetry Collector 功能。

如果我们能实现这些目标，就可以用每台 VM 上运行的单个 OpenTelemetry Collector 替换我们整个 agent 套件。这些 Collector 将为我们的系统组件以及平台上运行的每个应用处理 logs、metrics 和 traces。

---

## 总结

**关键结论**

- Cloud Foundry 是一个大型多租户 PaaS 平台，运行着数千个应用和数十万个容器
- 团队面临的核心问题是如何可扩展地从数百个虚拟机和数千个容器中导出指标，并支持平台工程团队自由选择监控工具，而非强制单一方案
- 集成过程仅需约 200 行 Go 代码将 Cloud Foundry 的自定义格式转换为 OTLP

**行文脉络**

- 我们的诉求
- 我们评估了什么
- 为什么选择 OpenTelemetry
- 我们如何将 OpenTelemetry 与现有指标系统集成
- 这对 Cloud Foundry 平台工程团队意味着什么
- 下一步

*（本段由正文结构与核心要点自动整理。）*
