# OpenChoreo 里由 OpenTelemetry 驱动的分布式追踪与 Kubernetes 事件

> 原文标题：OpenTelemetry-powered distributed tracing and Kubernetes events in OpenChoreo
> 原文链接：https://www.cncf.io/blog/2026/10/27/opentelemetry-powered-distributed-tracing-and-kubernetes-events-in-openchoreo/
> 发布日期：2026-10-27
> 原文作者：Nilushan Costa、Akila Induranga，WSO2

---

## 核心要点

- OpenChoreo 是 CNCF Sandbox 项目，把平台拆成**控制面、数据面、工作流面、可观测性面、体验层**，可观测性是内建支柱而不是事后加装。
- 可观测性面的核心是 **Observer**，采用六边形（ports & adapters）架构：一侧暴露 logs / metrics / tracing API 供门户、CLI、agent 查询，另一侧通过有公开规范的 adapter API 接存储后端，换后端 = 换一个 Helm chart。
- 分布式追踪走标准 OTLP 管线：`otlp receiver`（每个数据面本地部署）→ `k8sattributes`（把 span 关联到 Pod 并映射成 project / component / environment）→ `tail_sampling`（看到整条 trace 后再决策）→ 导出到中央 Collector 或云后端。
- Kubernetes 事件默认只保留约 **1 小时**，而且无法像 span 那样靠 Pod 关联来增强；OpenChoreo 因此做了一个**专用 Collector 发行版**，用 `k8s_events` receiver + 自研 `k8seventenrich` processor 把事件的 label / annotation / owner 引用变成 `k8s.object.*` 资源属性。
- 该 enrichment 全部走 cluster-wide 的 informer 内存缓存，**事件路径上不产生额外 API server 调用**；collector 以单副本运行，保证每个事件只被记录一次。
- 事件与追踪都汇入门户对应的 Traces / Events 标签页，并通过可观测性 MCP server 以工具形式暴露给 AI agent，让 agent 也能用这些数据排障。

## 导读

IDP 承诺一条「黄金路径」，把构建、测试、部署、观察都串起来；但可观测性这块往往要接十几个组件、管几十张看板，于是它从开发者的问题变成了平台的问题。这篇来自 WSO2 的文章讲 OpenChoreo 怎么只用一个 OpenTelemetry Collector 承接两个平台能力：完整的分布式追踪，以及会被持久化并增强的 Kubernetes 事件。前者是标准管线，后者是全文最有价值的部分——它解释了为什么事件不能复用 span 的增强方式，以及一个自研 processor 如何靠 informer 缓存做到零额外 API 调用。如果你在做平台侧的可观测性收口，这两节的取舍值得抄。

---

把代码从开发者的编辑器送进生产，意味着构建、测试、部署，然后还要理解它跑起来之后的行为。内部开发者平台（IDP）承诺为这一整段流程提供一条「黄金路径」，让开发者专注业务逻辑，而不是去接线各种工具。可观测性是这条路径上重要的一环，它帮助理解工作负载在做什么。但可观测性工具太多、要接的组件太多、要管的看板也太多。于是可观测性已经变成一个平台问题。

本文讨论 OpenChoreo 如何用 OpenTelemetry 应对这个问题。它用 OpenTelemetry Collector 交付两个平台能力：分布式追踪，以及持久化、被增强过的 Kubernetes 事件。

## OpenChoreo 是什么？

[OpenChoreo](https://openchoreo.dev/) 是一个 CNCF Sandbox 项目：面向 Kubernetes 的模块化开源内部开发者平台。构建、部署、观测和保护应用都开箱可用，而且不断增长的模块生态让平台团队可以换入自己偏好的工具。

OpenChoreo 把平台拆成若干个面（plane），每个面都跑在 Kubernetes 上。控制面管理平台状态。一个或多个数据面运行工作负载。可选的工作流面运行构建和测试工作流，可观测性面收集并提供可观测性数据。在这些之上，体验层为人和 AI agent 提供入口：一个基于 Backstage 的门户、一个 CLI、IDE 集成，以及 MCP server。

{{< figure src="/images/posts/cncf/1643-opentelemetry-powered-distributed-tracing-and-kubernetes-events-in-openchoreo/01-planes.svg"
    caption="OpenChoreo 的面（plane）划分：体验层是入口，控制面管理平台状态，数据面运行工作负载并把运行期遥测送到可观测性面，后者再通过门户查询回到体验层。" >}}

## 可观测性是一根核心支柱

一个 IDP 只有在你能够看到平台、尤其是看到工作负载上正在发生什么之后才算完整。这正是 OpenChoreo 从第一天就把可观测性做进去、而不是后来再补的原因。可观测性面从整个平台收集日志、指标、trace 和事件。

这个面的中心是 Observer，它遵循六边形（也就是「端口与适配器」）架构。一侧，它暴露日志、指标和追踪 API（入站端口），供门户、CLI 和 agent 查询。另一侧，它通过带公开规范的 adapter API 连接存储后端。每个后端都以[生态模块](https://github.com/openchoreo/community-modules)的形式交付，实现相应的 adapter，所以把 trace 从 OpenSearch 换到 AWS X-Ray，只是装一个不同的 Helm chart，而不是改平台。

> 💡 **译注**：这里的关键设计是「后端可替换」被做成了架构约束而不是文档承诺。六边形架构把「谁查询」和「数据存哪」彻底隔开：adapter API 是公开的 spec，生态模块是实现方。这样做的代价是每个后端都得实现一套 adapter（所以文章后面提到的追踪模块目前只有 5 个），收益是平台核心不需要知道 OpenSearch 或 X-Ray 的存在——对一个要卖给不同云环境的企业级 IDP 来说，这笔交易是划算的。

## OpenTelemetry 嵌在哪里

OpenChoreo 在两个能力上依赖 OpenTelemetry Collector：分布式追踪背后的遥测管线，以及一个专门用来捕获 Kubernetes 事件的 Collector 发行版。

### 分布式追踪

没有分布式追踪，调试一个横跨几十个微服务的请求会非常困难。在 OpenChoreo 里，开发者用对应语言的标准 OpenTelemetry SDK 给自己的应用插桩，并通过 OTLP 导出 span。接下来就交给 Collector 管线：

- **接收。** `otlp` receiver 从工作负载摄入 span。每个数据面本地都跑一个 Collector，所以 span 在离开它所属的集群之前就被处理了。
- **增强。** [k8sattributes](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/k8sattributesprocessor) processor 把每个 span 匹配到产生它的 Pod，并附上该 Pod 的 Kubernetes 元数据。由于 OpenChoreo 给它部署的每个工作负载都打了标签，这些标签能把每个 span 映射回 OpenChoreo 的概念：它属于哪个项目、组件和环境。
- **采样。** [tail_sampling](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor) processor 在看过一条 trace 的 span 之后才决定是否保留，所以决策可以基于整条 trace，而不是靠第一个 span 去猜。
- **导出。** 增强后的 trace 被转发到可观测性面的中央 Collector，或者用 googlecloud、awsxray、azuremonitor 这些 exporter 直接送到云后端。`otlphttp` exporter 覆盖 OTLP 原生后端，auth 扩展则为每个 exporter 提供凭证。

追踪模块目前可用于 OpenSearch、OpenObserve、AWS X-Ray、Azure Application Insights 和 Google Cloud Trace。

Trace 出现在 OpenChoreo 门户的 Traces 标签页里，可以按组件、环境和时间范围过滤，所以开发者不用离开门户就能排障。可观测性 MCP server 通过工具暴露同样的追踪数据，因此 AI agent 也能用分布式 trace 来调试应用。

{{< figure src="/images/posts/cncf/1643-opentelemetry-powered-distributed-tracing-and-kubernetes-events-in-openchoreo/02-tracing-pipeline.svg"
    caption="追踪管线：每个数据面本地的 Collector 先用 k8sattributes 把 span 关联到 Pod 并映射成 OpenChoreo 的 project / component / environment，再交给 tail_sampling 基于整条 trace 做决策，最后导出到中央 Collector 或云后端。" >}}

### 持久化的 Kubernetes 事件

并非所有事故都会出现在应用日志或 trace 里。当一次部署因为撞到资源上限而在黑色星期五无法扩容时，证据活在 Kubernetes 事件里。平台工程师会去敲 `kubectl get events`，但默认情况下 API server 只保留事件大约一个小时。等到有人开始排查事故时，解释事故的那些事件往往已经不在了。

事件也不适用追踪那套增强方式。事件是关于许多类对象的，包括 Pod、Deployment、ReplicaSet 和 Job，所以它们无法像 span 那样通过 Pod 关联绑定到某个工作负载。OpenChoreo 提供了一个[专用 Collector 发行版](https://github.com/openchoreo/community-modules/tree/main/observability-events-otel-collector)来补上这个缺口：

- **收集。** 来自 Collector contrib 仓库的 [k8s_events](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/k8seventsreceiver) receiver 监听整个集群的事件。collector 以单副本运行，保证每个事件只被记录一次。
- **增强。** 一个自研 processor `k8seventenrich` 会查出每个事件所指的对象，并把它的 label、annotation 以及控制它的 owner 引用复制到事件上，作为资源属性：`k8s.object.label.<key>`、`k8s.object.annotation.<key>` 和 `k8s.object.owner.{kind,name,uid}`。这些查找由集群范围的 informer 内存缓存提供，所以增强在事件路径上不会增加任何 API server 调用。
- **导出。** 经过 batch processor 之后，事件进入一个持久化的日志后端。该发行版内置 OpenSearch、OTLP（gRPC 与 HTTP）、AWS CloudWatch Logs 以及 debug 这几种 exporter，覆盖了 OpenSearch、OpenObserve 这类后端。

{{< figure src="/images/posts/cncf/1643-opentelemetry-powered-distributed-tracing-and-kubernetes-events-in-openchoreo/03-events-pipeline.svg"
    caption="事件管线：k8s_events receiver 监听全集群事件，k8seventenrich 从 in-memory informer 缓存补齐对象元数据，再经 batch 写入持久化日志后端——因此 events 不会随 API server 的一小时保留期一起消失。" >}}

由于增强后的 label 携带 OpenChoreo 自己的标识符，门户可以在每个组件的 Events 标签页里展示它的事件，带上项目、组件和环境信息，即便 API server 早就把它们丢弃了。这让事件成为可观测性里一种长期存在的层，而不是转瞬即逝的一层。

该发行版以生态模块的形式发布，用 Helm 安装进可观测性面：

```
helm upgrade --install observability-events-otel-collector \
  oci://ghcr.io/openchoreo/helm-charts/observability-events-otel-collector \
  --namespace openchoreo-observability-plane --create-namespace \
  --version 0.2.0
```

开箱即用时，它通过 debug exporter 打印增强后的事件。该模块的 README 说明了如何把它指向 OpenSearch、OpenObserve 或 CloudWatch Logs。

## 为什么选 OpenTelemetry？

有四点优势让 OpenTelemetry 成为 OpenChoreo 可观测性面的正确选择：

- **默认厂商中立。** 一个按厂商定制的 agent 会把平台绑死在某个后端上。OTLP 是开放标准，Collector 是厂商中立的，而且两者都有广泛的厂商支持。
- **大多数任务都有现成组件。** Collector 的 receiver / processor / exporter 目录覆盖了 OpenChoreo 需要组装的绝大部分能力，所以每条管线的大部分内容都是配置而不是代码。
- **多语言 SDK。** 开发者用自己已经在用的语言插桩，平台不必关心是哪种语言。
- **可扩展的核心。** 当没有现成组件可用时（比如事件增强），在核心发行版上写一个自研 processor 只是一小段可测试的 Go 代码。OpenChoreo 团队计划把它贡献回 OpenTelemetry 社区。

## 自己试一下

[GCP 微服务示例](https://github.com/openchoreo/openchoreo/tree/main/samples/gcp-microservices-demo)把 Google 的微服务演示部署在 OpenChoreo 上。跑起来之后，你可以跟踪一个请求穿过各个服务，找出它在哪变慢或失败，然后查阅某次部署动作背后的事件，看看集群实际做了什么。

## 收尾

OpenChoreo 展示了 Collector 的 receiver、processor 和 exporter 能为平台团队带来什么。标准组件处理摄入、增强、采样和导出；一个小小的自研 processor 补上了它们覆盖不到的缺口。通过把增强后的 trace 和持久化的 Kubernetes 事件带进开发者门户，OpenChoreo 把更多 Kubernetes 运维负担从开发者身上拿走，让他们能回到写软件这件事上。

想了解更多或参与进来，可以访问 [openchoreo.dev](https://openchoreo.dev/)、在 [Slack](https://openchoreo.dev/slack) 加入社区，或者在 [GitHub](https://github.com/openchoreo/openchoreo) 上探索这个项目。

观看 [OTel in Practice](https://www.youtube.com/live/yyJmBj8k7mk) 这场分享，看看 OpenTelemetry 与 OpenChoreo 的实际配合。

---

## 总结

- **把可观测性当作平台能力来做。** OpenChoreo 用「面」的划分把可观测性收口成一个独立平面，开发者只面对 Traces / Events 两个标签页，不必自己接后端。
- **六边形架构换来后端可替换。** Observer 一侧是查询 API，另一侧是带公开规范的 adapter API，换存储后端只是换一个生态模块的 Helm chart——代价是每个后端都要单独实现 adapter。
- **追踪管线的四个阶段各有其必要性。** 本地 Collector 保证数据不出集群先处理，`k8sattributes` 把技术元数据翻译成平台概念（project / component / environment），`tail_sampling` 基于整条 trace 决策，多种 exporter 覆盖云后端。
- **事件不能复用 span 的增强路径。** 事件关联的是 Pod、Deployment、ReplicaSet、Job 等多种对象，只能按对象引用去查；自研 `k8seventenrich` 用 informer 内存缓存补齐 label / annotation / owner，把 API server 调用从事件路径上彻底去掉。
- **单副本是有意为之。** 事件 Collector 以单副本运行以避免重复记录，这与追踪侧可以水平扩展的本地 Collector 形成对比，是数据语义决定的部署形态差异。
- 一句话概括：标准 Collector 组件承担了摄入、增强、采样、导出的全部环节，唯一覆盖不到的缺口（事件增强）用一小段可测试的 Go 代码补上。