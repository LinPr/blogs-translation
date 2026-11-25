# 用最简单的方式把 Jaeger 和 OpenTelemetry 接起来

> 原文标题：Jaeger with Opentelemetry in an easy way
> 原文链接：https://www.cncf.io/blog/2023/10/02/jaeger-with-opentelemtry-in-an-easy-way/
> 发布日期：2023-10-02
> 原文作者：Afzal Ansari

---

## 核心要点

- OpenTelemetry SDK 可以直接把遥测数据发给 Jaeger Collector（走 OTLP），此时链路是「应用 → Jaeger Collector → 存储 → Jaeger Query」，组件数最少。
- Jaeger 支持多种存储后端（Elasticsearch、Cassandra 等），Collector 负责校验、清洗与索引，Query 通过 `16686` 端口的 Web UI 提供检索。
- 把 OTel Collector 插在 SDK 与 Jaeger Collector 之间，可以让它代理采样请求（`/api/sampling`）、做聚合过滤、把数据分流到多个后端。
- OTel Collector 有三种典型部署形态：Application Sidecar（同 Pod 的边车）、Host Agent / Daemon（宿主机上的独立进程）、Central Cluster（集中式集群），按规模选。
- Jaeger Collector 的职责可拆成五步：接收、处理（解码/校验/解析 span）、存储与索引、采样（概率采样或自适应采样）、导出（同时支持 thrift 与 OTLP 两种入口）。
- 注意版本事实：Jaeger 对 Jaeger exporter 的支持已废弃，OTLP 成为推荐路径；`jaeger.thrift` 通过 UDP 的接法同样标记为 deprecated。

## 导读

这篇客座教程要解决的是一个很具体的困惑：Jaeger 和 OpenTelemetry 到底谁接谁、能不能不接。作者把答案拆成三段——先讲清 OTel 提供了哪些标准化的 API 与组件（instrumentation、tracing API、metrics API、context propagation、SDK、exporter、collector），再走一遍「SDK 直连 Jaeger」的最短链路，最后说明插入 OTel Collector 后多出来的能力与三种部署形态。文章的实用价值在于它把每个组件的职责划得很清楚：谁负责采样、谁负责校验、谁负责索引，以及出问题时该看哪一段。

---

*如果你在复杂环境里一开始就没弄懂某个东西，翻文档又找不到答案怎么办？* 那你就卡住了。你说得对，这篇文章就是通过降低终端用户的复杂度，让事情变简单。你可以用可视化的方式得到一张清晰的「谁和谁交互」的地图，从而充分利用 Jaeger 与 OpenTelemetry 组合带来的灵活性。本文会详细讲如何以简化的方式提升在 Kubernetes 上运行工作负载的效率与成本。

**OpenTelemetry** 是一个开源的可观测性框架，提供标准化的 API 与组件，用于采集和导出遥测数据。

**以下是 OpenTelemetry 中标准化 API 与组件的一些例子：**

`Instrumentation Libraries`：OpenTelemetry 为 Java、Python、Go 等主流编程语言提供插桩库，例如面向 Go 应用的 OpenTelemetry-GO SDK。这些库提供标准化的 API，用来给应用添加插桩。举例来说，OpenTelemetry 提供用于捕获 trace、记录 metric 和捕获上下文信息的 API。

`Tracing API`：OpenTelemetry 定义了一套标准化的 tracing API，让开发者能够跨系统的不同组件捕获并传播分布式 trace。这套 API 包含创建 span、给 span 添加 attribute 与 event、管理上下文传播等方法。

`Metrics API`：OpenTelemetry 提供标准化的 metrics API 用于采集和导出指标数据。它提供定义和记录各类指标的方法，例如 counter、gauge、histogram 和 summary。

`Context Propagation`：OpenTelemetry 定义了标准化的上下文传播机制，让上下文信息能够跨服务边界传递。这一传播机制确保 trace 与上下文信息在分布式系统的各组件之间传递，从而实现端到端的可观测性。

`OpenTelemetry SDKs`：OpenTelemetry SDK（软件开发工具包）提供与具体实现相关的库和组件，方便使用 OpenTelemetry API。SDK 中包含把遥测数据发送到各类后端系统的 exporter、用于转换与丰富数据的 processor，以及其他工具组件。

`Exporters`：OpenTelemetry 支持多种 exporter，可把遥测数据送到不同的后端系统做存储、分析和可视化。支持的 exporter 包括 Jaeger（已废弃）、Prometheus、Zipkin、Elasticsearch 等。这些 exporter 提供了一种一致的方式，把遥测数据导出到不同的可观测性工具与平台。

`OpenTelemetry Collectors`：OpenTelemetry Collector 是从应用和系统接收遥测数据的组件，负责执行聚合、过滤、导出等任务。它让遥测数据在送到后端系统之前能够被集中管理和处理。

> 💡 **译注**：这里列出的七项其实是 OTel 的分层结构，从下往上依次是「规范定义的 API → 语言 SDK 实现 → 数据出口」。理解这一点的意义在于：换后端（Jaeger 换成 Tempo 或任何 OTLP 兼容系统）时你只需要换 exporter 的配置，插桩代码一行都不用动——这正是 OTel 把 vendor-neutral 当作核心卖点的原因。而 Jaeger exporter 被废弃、只保留 OTLP，是这套分层在 2023 年的一次实际收敛。

### 一个应用是如何被插桩的

用最简单的方式理解：当应用用 OpenTelemetry SDK 完成插桩后，它就开始产生遥测数据，其中包含分布式 trace。SDK 采集这些数据，并提供与不同 exporter 的集成。就 Jaeger 而言，OpenTelemetry SDK 可以把遥测数据直接发送给 Jaeger Collector。

**流程是这样运转的：**

插桩（Instrumentation）：开发者使用 OpenTelemetry SDK 为自己的应用插桩。这一步涉及添加代码，用于捕获分布式 trace、metric 和日志等遥测数据。

数据采集（Data Collection）：OpenTelemetry SDK 从被插桩的应用中采集遥测数据，其中包括捕获代表请求在分布式系统各组件之间流转过程的 trace。

Jaeger Collector：Jaeger Collector 从 OpenTelemetry SDK 接收遥测数据。它充当中间组件，负责对数据做校验与清洗/丰富等处理。

Jaeger 存储后端（Jaeger Storage Backend）：Jaeger 支持多种存储后端，例如 Elasticsearch、Cassandra 等，它们提供持久化与查询 trace 数据的底层基础设施。Jaeger Collector 收到遥测数据后，会把它转发给存储后端，由后者负责存储和检索采集到的 trace，以便在 Jaeger UI 或其他监控工具中分析、可视化分布式 trace。

Jaeger Query 服务（Jaeger Query Service）：Jaeger Query 是一个对外暴露 API、从存储中检索 trace 的服务，并托管一个 Web UI 用于查询和分析 trace 数据。它让用户能够基于采集到的 trace 探索并洞察分布式系统的行为、性能与依赖关系。例如，可以通过对 `https://jaeger-query:16686/api/traces/{trace-id-hex-string}` 发起 GET 请求来取回一条 trace。

{{< figure src="/images/posts/cncf/550-jaeger-with-opentelemtry-in-an-easy-way/01-trace-pipeline.svg"
    caption="OpenTelemetry SDK 直连 Jaeger 的最短链路：SDK 用 OTLP 把 span 推给 Collector，Collector 校验并建索引后落库，Jaeger Query 再按 trace-id 从存储中取回。" >}}

### OTel Collector 如何代理采样请求，以及它的几种部署模式

当被插桩的应用产生采样请求时，它会把请求发给 OpenTelemetry（OTEL）Collector，而不是直接与 Jaeger 后端组件通信。OpenTelemetry Collector 从应用接收这些采样请求，然后代替应用把它们转发给 Jaeger 后端。在这个代理式部署中，OpenTelemetry Collector 负责处理应用与 Jaeger 后端之间的通信：它把应用的采样请求传给后端，再把响应回传给应用。

把 OpenTelemetry Collector 放在 OpenTelemetry SDK 与 Jaeger Collector 之间后，就可以利用 Collector 的能力对 trace 数据做额外处理、与其他遥测数据源整合，并施加自定义逻辑。这种部署让 trace 数据在进入 Jaeger 系统之前能够被更高级地管理与分析。

OpenTelemetry Collector 可以按应用与基础设施的具体需求和架构，以不同模式部署。

`例如：Central Cluster 部署`

以下是 OpenTelemetry Collector 三种常见的部署选项：

`Application Sidecar`：在这种部署模式下，OpenTelemetry Collector 作为 sidecar 容器，与你的应用容器部署在同一个 Pod 或部署单元内。sidecar 模式让 Collector 能够直接从应用采集遥测数据，而不需要对应用代码做任何修改。sidecar 容器从应用接收遥测数据，执行聚合、过滤、导出等任务，然后可以把处理后的数据转发给目标后端系统，包括 Jaeger Collector。

`Host Agent / Daemon`：在这种模式下，OpenTelemetry Collector 作为宿主机上的独立进程安装运行，或作为后台服务运行。Collector 扮演 agent 或 daemon 的角色，与宿主机上的应用一同运行。它可以采集同一宿主机上多个应用的遥测数据，并执行聚合、过滤、导出等任务，然后把处理后的数据发送给 Jaeger Collector 或其他后端系统。

`Central Cluster`：在这种模式下，OpenTelemetry Collector 部署成一个集中式的 Collector 实例集群，从基础设施中的各类应用和系统接收遥测数据，如下图所示。这种部署模式适合你有多个应用分布在不同宿主机或集群上的大规模环境。集中式的 Collector 集群从应用采集遥测数据，执行聚合、过滤和导出，并能处理数据并转发给 Jaeger Collector 或其他后端系统。集中式集群部署为在整个基础设施范围内采集和管理遥测数据提供了一种可扩展、集中化的方式。

### Jaeger Collector 如何与其他组件协同

Jaeger Collector 是 jaeger-collector 的多个实例，可以并行运行，让数据经过一条处理流水线做校验与清洗/丰富，然后存入存储后端。Jaeger 内置支持多种存储后端，同时也提供可扩展的插件框架用于实现自定义存储插件，详见[文档](https://www.jaegertracing.io/docs/1.46/deployment/#span-storage-backends)。

**以下是 Jaeger Collector 处理追踪数据的流程：**

**数据接收（Data Reception）**：Jaeger Collector 是追踪数据进入 Jaeger 系统的入口。

**数据处理（Data Processing）**：一旦 Jaeger Collector 收到遥测数据，就会执行必要的处理任务。这包括解码、校验和解析收到的数据，从中提取构成一条 trace 的各个 span。Collector 还会按配置执行必要的转换或数据丰富。

**存储与索引（Storage and Indexing）**：处理完遥测数据后，Jaeger Collector 把提取出的 trace 存入合适的存储后端，例如 Elasticsearch 或 Cassandra。Collector 确保 trace 被高效地索引与组织，从而支持快速有效的查询与检索。

**采样（Sampling）**：Jaeger Collector 可以施加采样策略，控制实际存储和分析的 trace 数量。它可以使用不同的采样技术，包括概率采样或自适应采样（在 `/api/sampling` 上提供策略），根据预定义规则或动态条件决定哪些 trace 应该被存储。

**导出（Exporting）**：除存储 trace 数据之外，Jaeger Collector 还可以把处理后的 trace 导出到外部系统或 exporter，以便与其他监控或可观测性平台集成。它以 ***jaeger.thrift*** 格式通过 UDP 上的二进制 thrift 协议直接接收客户端发来的 span（POST 到 `/api/traces`，该方式已废弃，由 OTel SDK 支持取代）；若设置 `--collector.otlp.enabled=true`，也能以 OpenTelemetry 的 ***OTLP*** 格式接收。这使得采集到的 trace 数据能够被 Jaeger 系统之外的各类工具和应用利用，例如 [jaeger-remote-storage](https://www.jaegertracing.io/docs/1.46/deployment/#remote-storage-component)。

{{< figure src="/images/posts/cncf/550-jaeger-with-opentelemtry-in-an-easy-way/02-with-without-otel-collector.svg"
    caption="两种接法的差别：直连时采样请求由 SDK 或 Jaeger Collector 处理；插入 OTel Collector 后，它作为代理转发采样请求，并可在数据入 Jaeger 之前做聚合、过滤与分流。" >}}

### 结论

总结一下，我们探讨了分布式追踪的三个关键方面：应用如何被插桩、OpenTelemetry（OTEL）Collector 在管理采样请求上的角色及其部署模式，以及 Jaeger Collector 在更大的追踪生态中如何协同工作。

<https://www.jaegertracing.io/docs/1.46/architecture/#with-opentelemetry>

---

## 总结

- **OTel 与 Jaeger 是分层关系，不是替代关系。** OTel 管「怎么产生和导出」，Jaeger 管「怎么存和怎么看」，两者在 OTLP 这个接口上对接。
- **最短链路适合起步，多一跳适合规模化。** 直连方案组件少、好排查；一旦需要代理采样、聚合过滤或按后端分流，就引入 OTel Collector。
- **采样策略有两个执行位置。** 概率采样与自适应采样既可以由 SDK 决定，也可以由 Jaeger Collector 通过 `/api/sampling` 下发策略——选哪边取决于你想在客户端省流量还是在服务端保灵活。
- **三种 Collector 部署模式对应三种规模。** Sidecar 耦合最紧、改动最小；Daemon 适合单机多应用；Central Cluster 面向跨集群的大规模场景。
- **注意 deprecated 标记。** Jaeger exporter 与 `jaeger.thrift` over UDP 都已废弃，新接入应直接走 OTLP，否则会在升级时返工。

一句话：Jaeger 负责「看清」，OpenTelemetry 负责「送上」，中间要不要加一个 Collector，取决于你需要多少加工能力。
