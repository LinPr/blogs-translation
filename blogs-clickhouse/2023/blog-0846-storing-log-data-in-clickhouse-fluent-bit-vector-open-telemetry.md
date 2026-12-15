# 用 ClickHouse 构建可观测性方案 —— 第 1 篇：日志

> 原文标题：Building an Observability Solution with ClickHouse - Part 1 - Logs
> 原文链接：https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry
> 发布日期：2023-01-11

---

## 核心要点

- 日志、指标、链路追踪是同一类「实时分析问题」：一行一条、按时间查询，因此 ClickHouse 的列式存储和压倒性压缩率可以直接复用，无需另建一套专用存储。
- 三种 agent 方案可选：OTEL Collector 走 **native 协议**、Vector 走 **HTTP + JSON**、Fluent Bit 走 **通用 HTTP**。同一个每天约 **100GB** 的集群实测压缩比分别是 **14.1x**、**21.13x**、**33.04x**。
- 小规模部署可以只部署 agent（DaemonSet），大规模必须加 aggregator：agent 只负责转发、少扰动业务，aggregator 负责富化、过滤、统一 schema、攒批与可靠投递。
- Fluent Bit 的 HTTP 输出**不做任何批量**，必须靠加大 flush interval 或启用 ClickHouse 的异步插入（`async_insert`）来避免「too many parts」。
- `wait_for_async_insert` 直接决定投递语义：设为 `1` 更可靠但吞吐下降，设为 `0` 可能在被完整处理之前就确认，进程崩溃会丢数据。
- Kubernetes 的 label / annotation 必须用 `Map` 类型而非展开成列，否则会列爆炸；但要清楚查询 Map 的某个 key 会读取整列。

## 导读

这篇是 ClickHouse 可观测性系列的第一篇，要回答的问题是：把 Kubernetes 上的日志落到 ClickHouse，采集端到底该选什么、schema 该怎么设计、那些「too many parts」和压缩比失真的坑在哪。作者用约 20 个节点、每天约 100GB 日志的真实环境，把 OTEL Collector、Vector、Fluent Bit 三种 agent 分别在 agent-only 与 agent+aggregator 两种架构下跑了一遍，给出各自的建表语句、实测压缩率和常用查询。读完你能判断自己的规模该不该加 aggregator，以及在 Fluent Bit 那条 HTTP 通道上投递保证究竟被谁决定。

---

## 目录

- [引言](#introduction)
- [可观测性架构](#observability-architectures)
- [Agent](#agents)
  - [Open Telemetry (OTEL) Collector（alpha）](#open-telemetry-otel-collector-alpha)
  - [Vector（beta）](#vector-beta)
  - [Fluent Bit](#fluent-bit)
- [互操作性以及如何选一套栈](#interoperability-and-choosing-a-stack)
- [压缩](#compression)
- [查询与可视化日志](#querying--visualizing-logs)
- [结论](#conclusion)

## 引言 {#introduction}

![building_logs_solution-2.png](https://clickhouse.com/uploads/building_logs_solution_2_503a1fe8cb.png)

作为高性能 OLAP 数据库，ClickHouse 被用于许多场景，包括[时间序列](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)数据的实时分析。场景的多样性推动了大量[分析函数](https://clickhouse.com/docs/en/sql-reference/functions/)的产生，它们能帮助查询绝大多数数据类型。这些查询能力加上极高的压缩率，正让越来越多的用户把 ClickHouse 用于存储可观测性数据。这类数据有三种常见形态：日志、指标、链路追踪。在这个系列博客中，我们会探索这三大「支柱」如何被采集、以最优方式存储、查询与可视化。

本文从日志开始，讨论采集与查询的各种可能性。我们尽量保证示例可复现。同时提醒：各 agent 对 ClickHouse 特定数据类型的支持仍在持续演进，本文反映的是 2023 年 1 月这个生态的状态。因此我们始终建议用户查阅文档与相关 issue。

虽然示例假设的是现代架构——用户需要从 Kubernetes 集群采集日志——但其中的建议并不依赖 Kubernetes，同样适用于自管理服务器或其他容器编排系统。我们用开发云环境做测试，约 20 个节点每天产生约 100GB 日志。请注意我们没有对 agent 做任何调优，也没有测量它们的资源开销——建议用户在生产部署前自行调研或实测。本文也聚焦数据采集，只提出 schema 与数据模型的建议，优化留到后续文章。

在我们的示例中，数据存储在 [ClickHouse Cloud](https://clickhouse.com/cloud) 服务里——你可以在几分钟内用免费试用起一个集群，基础设施交给我们，你直接开始查询。

> **Note**：本文使用的所有可复现配置示例都可以在这个[仓库](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution)中查阅。

## 可观测性架构 {#observability-architectures}

大多数 agent 在大规模采集可观测性数据时都采用同一套架构模式，即 agent 与 aggregator 的概念。小规模部署可以忽略后者：agent 部署在靠近数据源的位置，负责处理数据并直接通过 HTTP 或 native 协议发送给 ClickHouse。在 Kubernetes 环境中，这意味着把 agent 部署为 [Daemonset](https://kubernetes.io/docs/concepts/workloads/controllers/daemonset/)，在每个 K8s 节点上放一个 [agent pod](https://kubernetes.io/docs/concepts/workloads/pods/)，负责采集其他容器的日志（通常从磁盘读取）。

这套架构对不需要高持久性或高可用性的用户、以及 agent 数量少且改配置成本低的场景已经足够。但用户要意识到，这可能导致大量小批量插入，尤其当 agent 被配置为频繁 flush 时——比如因为需要数据尽快可查以定位问题。这种情况下，用户应考虑让 agent 使用[异步插入](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts/)，以避免[分区片（parts）过多](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse)带来的常见问题。

![agent_architecture.png](https://clickhouse.com/uploads/agent_architecture_bd0e3a1af7.png)

更大的部署会引入 aggregator 或 gateway 的概念。这时把更轻量的 agent 部署在靠近数据源处，只负责把数据转发给 aggregator，从而降低影响现有服务的可能性。aggregator 负责富化、过滤、确保 schema 被应用等处理步骤，同时负责攒批与可靠地投递到 ClickHouse。aggregator 通常以 [Deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) 或 [Statefulset](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/) 部署，需要时可做副本以实现高可用。

![aggregator_architecture.png](https://clickhouse.com/uploads/aggregator_architecture_8485f75130.png)

{{< figure src="/images/posts/clickhouse/blog-0846-storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry/01-flow.svg" caption="日志采集的两级架构：agent 贴近数据源只做转发，aggregator 承担富化、攒批与可靠投递，最终以 native 或 HTTP 写入 ClickHouse。" >}}

除了把负载从可能很关键的业务服务上移开，这套架构还允许数据被攒成更大的块插入 ClickHouse。这一点很重要，因为它契合 ClickHouse 的[插入最佳实践](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts/#:~:text=Generally%2C%20we%20recommend%20inserting%20data,between%2010%2C000%20to%20100%2C000%20rows.)。

上面这套架构简化了一个企业级架构——真实环境还要考虑数据在哪里缓冲、负载均衡、高可用、复杂路由，以及把记录（归档）系统与分析系统分开的需求。这些概念 Vector 的文档[这里](https://vector.dev/docs/setup/going-to-prod/)讲得很细。虽然讲的是 Vector，但原则同样适用于本文讨论的其他 agent。这类架构的一个重要性质是：agent 与 aggregator 可以是异构的、[混用不同的技术](https://vector.dev/docs/setup/going-to-prod/architecting/#choosing-agents)，在采集不同类型数据时尤其如此，因为有些 agent 在不同的可观测性支柱上更擅长。

> 💡 **译注**：为什么 aggregator 这一层不能省？关键在于 ClickHouse 的写入模型——每次 INSERT 都会在磁盘上生成一个新的 part，后台再异步 merge。part 数量一旦失控（业界俗称「too many parts」），merge 跟不上，写入就会被拒绝。agent 侧为了「日志尽快可查」天然倾向小批量高频次写，这与 ClickHouse 偏好的「10,000 到 100,000 行一批」正好冲突。aggregator 存在的真正价值不是省 CPU，而是把 N 个 agent 的高频小写收敛成一个可控的批次节奏；这也是后面 Fluent Bit 那节反复强调 flush interval 与异步插入的原因。

## Agent {#agents}

在 ClickHouse，用户主要倾向四种 agent 技术：Open Telemetry Collector、Vector、FluentBit 和 Fluentd。后两者同源、概念也有大量重合。为简洁起见我们只讨论 FluentBit——它更轻量，对 Kubernetes 的日志采集已经够用——但 Fluentd 也是有效方案。这些 agent 既可以扮 aggregator 角色，也可以扮 collector 角色，并且可以[一起使用（有一些限制）](#interoperability-and-choosing-a-stack)。虽然术语不同，它们都采用统一架构：可插拔的 inputs、filters/processors 和 outputs。ClickHouse 要么被作为官方 output 支持，要么通过通用 HTTP 支持来集成。

不过在下面的示例中，我们会让每个 agent 同时承担 aggregator 与 collector 两种角色。为了有简单的上手体验，我们使用各 agent 的官方 Helm chart，指出重要的配置改动，并分享 `values.yaml` 文件。

我们的示例中 aggregator 用单副本，但这些很容易部署成多副本并做负载均衡，以获得更好的性能与容错。所有 agent 都支持用 Kubernetes metadata 富化日志，这对后续分析至关重要，比如 pod 名、container id、日志来源于哪个节点。[Annotation](https://kubernetes.io/docs/concepts/overview/working-with-objects/annotations/) 与 [label](https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/) 也可以附加到日志条目上（FluentBit 与 Vector 默认开启）。这些通常稀疏但可能数量很多（上百个）；生产架构应评估它们的价值并做过滤。我们建议为它们使用 Map 类型以避免列爆炸，但这会带来[查询上的影响](#querying-the-map-type)。

所有 agent 在 aggregator 角色下都需要调优（通过 [resources](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) YAML 键），以避免 OOM 并跟上我们的吞吐（每天约 100GB）。这里的具体数值取决于 aggregator 数量与日志吞吐，但大型环境几乎总是需要调 resources。

### Open Telemetry (OTEL) Collector（alpha） {#open-telemetry-otel-collector-alpha}

[OpenTelemetry](https://clickhouse.com/engineering-resources/opentelemetry-otel) 是一组工具、API 和 SDK，用于埋点、生成、采集与导出可观测性数据。除了为大多数流行语言提供 agent，它还提供一个用 Golang 写的 [Collector 组件](https://opentelemetry.io/docs/collector/)，给出与厂商无关的「如何接收、处理、导出可观测性数据」的实现。通过支持多种输入格式（如 Prometheus 和 OTLP）以及广泛的导出目标（包括 ClickHouse），OTEL Collector 可以作为集中式处理网关。Collector 用 [receiver](https://opentelemetry.io/docs/collector/configuration/#receivers)、[processor](https://opentelemetry.io/docs/collector/configuration/#processors) 和 [exporter](https://opentelemetry.io/docs/collector/configuration/#exporters) 称呼它的三个阶段，用 [gateway](https://opentelemetry.io/docs/collector/deployment/) 称呼 aggregator 实例。

虽然它更常被用作 gateway/aggregator、承担攒批与重试等任务，Collector 也可以[作为 agent 部署](https://opentelemetry.io/docs/collector/deployment/)。[OTLP](https://opentelemetry.io/docs/reference/specification/protocol/) 是 [Open Telemetry 的数据标准](https://opentelemetry.io/docs/reference/specification/protocol/design-goals/)，用于 gateway 与 agent 实例之间通信，可走 gRPC 或 HTTP。我们下面会看到，这个协议也被 Vector 和 FluentBit 支持。

#### ClickHouse 支持

ClickHouse 在 OTEL exporter 中是通过[社区贡献](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter)支持的，支持日志与链路追踪（指标的支持有一个 [PR 正在评审](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/16477)）。与 ClickHouse 的通信通过官方 Go 客户端，走优化过的 native 格式和协议。

使用 Open Telemetry Collector 之前，用户应考虑以下几点：

* agent 使用的 ClickHouse 数据模型与 schema 是**硬编码**的。截至写作时，无法更改所用的类型或 codec。缓解办法是在部署连接器之前先建好表，从而强制你的 schema。
* exporter 并不随 OTEL 核心发行版分发，而是通过 `contrib` 镜像作为扩展提供。实际含义是：Helm chart 里要用正确的 docker 镜像。
* exporter 处于 alpha 阶段。虽然我们采集超过 1TB 日志都没遇到问题，但用户应遵循[Open Telemetry 给出的建议](https://github.com/open-telemetry/opentelemetry-collector#alpha)。OTEL 的日志用例相对较新，成熟度不及 Fluent Bit 或 Vector 的方案。

#### Kubernetes 部署

![otel_architecture.png](https://clickhouse.com/uploads/otel_architecture_e50c0a8c3d.png)

如果只采集日志，[官方 Helm chart](https://github.com/open-telemetry/opentelemetry-helm-charts/tree/main/charts/opentelemetry-collector) 是最简单的部署方式。在后续文章中，当我们给应用做埋点时，[operator](https://github.com/open-telemetry/opentelemetry-operator) 能提供自动埋点等特性以及其他部署模式（例如作为 sidecar）。不过对日志而言，基础 chart 已经够用。安装与配置 chart 的完整细节可以看[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/otel_to_otel)，其中包括部署 gateway 和 agent 的步骤以及示例配置。

注意 exporter 还支持 ClickHouse 原生的 [TTL 特性](https://clickhouse.com/docs/en/faq/operations/delete-old-data/#ttl)来做数据管理，并依赖按日期分区（由 schema 强制）。我们在[示例中把 TTL 设为 0](https://github.com/ClickHouse/examples/blob/d4d703633636c9282eb3589f52e64e34f1ab148f/observability/logs/kubernetes/otel_to_otel/gateway.yml#L81)，也就是禁用数据过期，但这是一个有用的特性、也是日志中常见的需求，其他 agent 的 schema 也可以很容易地用上。

#### 数据与 Schema

我们前面的示例把 aggregator 配置为向 `otel.otel_logs` 表发送数据。用一个简单的 SELECT 就能确认数据采集成功。

```sql
SELECT * FROM otel.otel_logs LIMIT 1 FORMAT Vertical

Row 1:
──────
Timestamp:          2023-01-04 17:27:29.880230118
TraceId:
SpanId:
TraceFlags:         0
SeverityText:
SeverityNumber:     0
ServiceName:
Body:               {"level":"debug","ts":1672853249.8801103,"logger":"activity_tracker","caller":"logging/logger.go:161","msg":"Time tick; Starting fetch activity"}

ResourceAttributes: {'k8s.container.restart_count':'0','k8s.pod.uid':'82bc65e2-145b-4895-87fc-4a7db48e0fd9','k8s.container.name':'scraper-container','k8s.namespace.name':'ns-fuchsia-qe-86','k8s.pod.name':'c-fuchsia-qe-86-server-0'}
LogAttributes:      {'log.file.path':'/var/log/pods/ns-fuchsia-qe-86_c-fuchsia-qe-86-server-0_82bc65e2-145b-4895-87fc-4a7db48e0fd9/scraper-container/0.log','time':'2023-01-04T17:27:29.880230118Z','log.iostream':'stderr'}

1 row in set. Elapsed: 0.302 sec. Processed 16.38 thousand rows, 10.59 MB (54.18 thousand rows/s., 35.02 MB/s.)
```

注意 collector 对 schema 有强主张，包括强制特定的 codec。这些对一般情况是合理选择，但也让用户无法按自己的需求调优配置——比如修改表的排序键以适配自己特定的访问模式。

这个 schema 用 `PARTITION BY` 来配合 TTL，具体来说它让「一天的数据」可以被高效删除。这可能对查询有正面也可能有负面影响。使用跳数 Bloom 索引是进阶话题，我们留到后续关于 schema 优化的文章。这里使用 Map 类型存放 Kubernetes 与日志属性，会影响我们的查询语法。

```sql
SHOW CREATE TABLE otel.otel_logs

CREATE TABLE otel.otel_logs
(
    `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
    `TraceId` String CODEC(ZSTD(1)),
    `SpanId` String CODEC(ZSTD(1)),
    `TraceFlags` UInt32 CODEC(ZSTD(1)),
    `SeverityText` LowCardinality(String) CODEC(ZSTD(1)),
    `SeverityNumber` Int32 CODEC(ZSTD(1)),
    `ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
    `Body` String CODEC(ZSTD(1)),
    `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
    `LogAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
    INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
    INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_log_attr_key mapKeys(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_log_attr_value mapValues(LogAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
    INDEX idx_body Body TYPE tokenbf_v1(32768, 3, 0) GRANULARITY 1
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, SeverityText, toUnixTimestamp(Timestamp), TraceId)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1
```

### Vector（beta） {#vector-beta}

[Vector](https://vector.dev/) 是一个开源（Mozilla Public License 2.0 许可）的可观测性数据管道工具，由 DataDog 维护，支持日志、指标与链路数据的采集、转换和路由。它以厂商无关为目标，支持多种 [input](https://vector.dev/docs/reference/configuration/sources/) 和 [output](https://vector.dev/docs/reference/configuration/sinks/)，其中包括 OTLP 协议，因此可以作为 Open Telemetry agent 的 aggregator。Vector 用 Rust 编写，用 [sources](https://vector.dev/docs/reference/configuration/sources/)、[transforms](https://vector.dev/docs/reference/configuration/transforms/) 和 [sinks](https://vector.dev/docs/reference/configuration/sinks/) 称呼它的三阶段管道。它是一个功能丰富的日志采集方案，在 ClickHouse 社区中越来越受欢迎。

#### ClickHouse 支持

ClickHouse 在 Vector 中通过一个[专用 sink](https://vector.dev/docs/reference/configuration/sinks/clickhouse/)（目前为 Beta）支持，通信走 [HTTP 协议、JSON 格式](https://github.com/vectordotdev/vector/blob/21d39317fb3268e5e26c81fdac41d9664e729251/src/sinks/clickhouse/http_sink.rs#L129-L155)，并且[插入时对请求做批处理](https://vector.dev/docs/reference/configuration/sinks/clickhouse/#buffers-and-batches)。虽然性能不如其他协议，但这把数据处理下推给了 ClickHouse，也让网络流量的排查更简单。虽然数据模型是强制的，但用户必须自己建目标表、自己选类型与编码。`skip_unknown_fields` 选项允许用户只建包含部分可用列的表，不在目标表中的列会被忽略。下面我们在 `vector` 数据库中建一张目标表，覆盖所有 post 列，包括来自 Kubernetes 富化的那些列。目前我们用的表排序键针对「按容器名过滤」做了优化。后续文章会讨论如何优化这个 schema。

```sql
CREATE database vector

CREATE TABLE vector.vector_logs
(
   `file` String,
   `timestamp` DateTime64(3),
   `kubernetes_container_id` LowCardinality(String),
   `kubernetes_container_image` LowCardinality(String),
   `kubernetes_container_name` LowCardinality(String),
   `kubernetes_namespace_labels`  Map(LowCardinality(String), String),
   `kubernetes_pod_annotations`  Map(LowCardinality(String), String),
   `kubernetes_pod_ip` IPv4,
   `kubernetes_pod_ips` Array(IPv4),
   `kubernetes_pod_labels` Map(LowCardinality(String), String),
   `kubernetes_pod_name` LowCardinality(String),
   `kubernetes_pod_namespace` LowCardinality(String),
   `kubernetes_pod_node_name` LowCardinality(String),
   `kubernetes_pod_owner` LowCardinality(String),
   `kubernetes_pod_uid` LowCardinality(String),
   `message` String,
   `source_type` LowCardinality(String),
   `stream` Enum('stdout', 'stderr')
)
ENGINE = MergeTree
ORDER BY (`kubernetes_container_name`, timestamp)
```

默认情况下，Vector 的 [Kubernetes log input](https://vector.dev/docs/reference/configuration/sources/kubernetes_logs/) 会创建列名中带 `.` 的列，例如 `kubernetes.pod_labels`。我们[不建议在 Map 列名中使用点号](https://github.com/ClickHouse/ClickHouse/issues/36146)，将来可能会废弃这种用法，所以请改用 `_`。在 aggregator 中用 transform 可以做到这一点（见下）。注意我们同时还拿到了 namespace 与 node 的 label。

#### Kubernetes 部署

![vector_architecture.png](https://clickhouse.com/uploads/vector_architecture_3bae462de6.png)

同样，我们首选 Helm 作为安装方式，使用官方 chart。aggregator 与 agent 的完整安装细节以及示例配置在这里。除了把 output 改成 ClickHouse，主要改动是需要一个 remap transform——它使用 Vector Remap Language (VRL) 确保列以 `_` 而非 `.` 作为分隔符。

#### 数据

用一个简单查询就能确认日志数据正在被插入：

```sql
SELECT *
FROM vector.vector_logs
LIMIT 1
FORMAT Vertical

Row 1:
──────
file:                        /var/log/pods/argocd_argocd-application-controller-0_33574e53-966a-4d54-9229-205fc2a4ea03/application-controller/0.log
timestamp:                   2023-01-05 12:12:50.766
kubernetes_container_id:
kubernetes_container_image:  quay.io/argoproj/argocd:v2.3.3
kubernetes_namespace_labels: {'kubernetes.io/metadata.name':'argocd','name':'argocd'}
kubernetes_node_labels:      {'beta.kubernetes.io/arch':'amd64','beta.kubernetes.io/instance-type':'r5.xlarge'...}
kubernetes_container_name:   application-controller
kubernetes_pod_annotations:  {'ad.agent.com/application-controller.check_names':'["openmetrics"]...'}
kubernetes_pod_ip:           10.1.3.30
kubernetes_pod_ips:          ['10.1.3.30']
kubernetes_pod_labels:       {'app.kubernetes.io/component':'application-controller'...}
kubernetes_pod_name:         argocd-application-controller-0
kubernetes_pod_namespace:    argocd
kubernetes_pod_node_name:    ip-10-1-1-210.us-west-2.compute.internal
kubernetes_pod_owner:        StatefulSet/argocd-application-controller
kubernetes_pod_uid:          33574e53-966a-4d54-9229-205fc2a4ea03
message:                     {"level":"info","msg":"Ignore '/spec/preserveUnknownFields' for CustomResourceDefinitions","time":"2023-01-05T12:12:50Z"}
source_type:                 kubernetes_logs
stream:                      stderr
```

### Fluent Bit {#fluent-bit}

[Fluent Bit](http://fluentbit.io) 是一个日志与指标处理及转发器。它历史上专注于日志，用 C 编写以尽量减少开销，目标是轻量且快速。代码最初由 TreasureData 开发，长期以 Apache 2.0 许可开源，是 Cloud Native Computing Foundation 项目。它被[多个云厂商](https://github.com/fluent/fluent-bit#fluent-bit-in-production)作为一等公民采用，[input、处理与 output](https://github.com/fluent/fluent-bit#plugins-inputs-filters-and-outputs) 特性与上面几个工具相当。

FluentBit 的管道使用 [inputs](https://docs.fluentbit.io/manual/concepts/data-pipeline/input)、[parsers](https://docs.fluentbit.io/manual/concepts/data-pipeline/parser)/[filters](https://docs.fluentbit.io/manual/concepts/data-pipeline/filter) 和 [outputs](https://docs.fluentbit.io/manual/concepts/data-pipeline/output)（另有 [buffer](https://docs.fluentbit.io/manual/concepts/data-pipeline/buffer) 与 [router](https://docs.fluentbit.io/manual/concepts/data-pipeline/router) 概念，超出本文范围）。aggregator 实例在这里被称为 [aggregator](https://fluentbit.io/blog/2020/12/03/common-architecture-patterns-with-fluentd-and-fluent-bit/)。

#### ClickHouse 支持

FluentBit 没有 ClickHouse 专用 output，依赖通用 [HTTP 支持](https://docs.fluentbit.io/manual/pipeline/outputs/http)。这能用，靠的是以 `JSONEachRow` 格式插入数据。但用户对这种方式要谨慎，因为该 output **不做任何批处理**。因此 FluentBit 需要恰当配置，以避免大量小批量插入和[「too many part」问题](https://clickhouse.com/blog/common-getting-started-issues-with-clickhouse)。用户还应知道 Fluent bit 把所有数据存在 chunk 里。这些 [chunk](https://docs.fluentbit.io/manual/administration/buffering-and-storage#chunks) 的数据结构是一个 tag 加最多 2MB 的 payload。在 Kubernetes 中，每个容器输出到由动态 tag 标识的独立文件，这个 tag 也被用于读取单个 chunk。这些 chunk 由 agent 按 [flush interval](https://docs.fluentbit.io/manual/v/1.3/configuration/file#config_section) 以 tag 为单位独立 flush 到 aggregator。aggregator 会为下游可能的路由保留 tag 信息，并用自己针对每个 tag 的 flush interval 设置来决定何时写入 ClickHouse。因此用户有两个选择：

* 在 agent 和 aggregator 上配置较大的 flush interval，即至少 10s。这可以奏效，但也可能造成惊群效应，导致写入 ClickHouse 出现尖峰。不过只要间隔足够大，内部 merge 应该能跟上。
* 把 output 配置为使用 ClickHouse 的异步插入——如果你不部署 aggregator 实例，这尤其推荐。它让 ClickHouse 来缓冲插入，是应对这种写入模式的[推荐做法](https://clickhouse.com/docs/en/optimize/asynchronous-inserts/)。[异步插入的行为可以调优](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts/)，这会影响对 Fluent Bit 的投递保证。具体来说，设置 [`wait_for_async_insert`](https://clickhouse.com/docs/en/operations/settings/settings/#wait-for-async-insert) 控制写入是在进入缓冲区时就被确认（`0`），还是在已被写成实际数据 part（并对读查询可见）之后才被确认。取值 `1` 提供更强的投递保证，代价是可能降低吞吐。注意 Fluent Bit 的 offset 管理与推进依赖于 output 的确认。`wait_for_async_insert` 取 `0` 可能意味着数据在被完整处理之前就收到确认，也就是后续失败可能发生，导致数据丢失。在某些场景下这或许可以接受。还要注意 [`async_insert_max_data_size`](https://clickhouse.com/docs/en/operations/settings/settings/#async-insert-max-data-size) 和 [`async_insert_busy_timeout_ms`](https://clickhouse.com/docs/en/operations/settings/settings/#async-insert-max-data-size) 这两个设置，它们控制缓冲区的具体 flush 行为。

> 💡 **译注**：`wait_for_async_insert` 这个开关容易被当成纯性能参数，但它本质是**语义**参数。`0` 的语义是「ClickHouse 收下并缓冲了就算成功」，而 Fluent Bit 会据此推进 offset、认为这批数据已经交付；如果缓冲区还没落成 part 时进程或节点挂了，这批数据既不在 Fluent Bit 的队列里，也不在 ClickHouse 的 part 里——两端都认为已经处理完，数据就真的消失了。`1` 则把确认点后移到 part 生成，offset 推进与磁盘落盘对齐。所以选值应该由「日志丢一行能不能接受」决定，而不是由压测吞吐决定。

如果用户不明确了解 ClickHouse，就必须在部署前先建好表。这一点和 Vector 类似：schema 决策交给用户。FluentBit 会创建嵌套深度大于 1 的 JSON Schema，这可能包含上百个字段，因为每个唯一的 label 或 annotation 都会生成一个独立列。我们上一篇博文建议为这个 `kubernetes` 列使用 [JSON 类型](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-semi-structured)。这把列创建推迟给 ClickHouse，允许根据数据动态创建子列。作为起步体验很好，但**并非最优**：用户无法使用 codec，也无法在表的排序键中使用特定子列（除非用 [JSONExtract](https://clickhouse.com/docs/en/sql-reference/functions/json-functions/)），导致压缩更差、查询更慢。在缺乏 label 与 annotation 管控的环境中，它还可能导致列爆炸。此外这个特性目前是实验性的。对这个 schema 更优化的做法是把 label 和 annotation 移到 [Map 类型](https://clickhouse.com/docs/en/integrations/data-formats/json#other-approaches)——这恰好把 `kubernetes` 列的嵌套深度降到 1。这需要我们在 processor 管道里稍微调整数据结构，得到如下 schema。

```sql
CREATE TABLE fluent.fluent_logs
(
    `timestamp` DateTime64(9),
    `log` String,
    `kubernetes` Map(LowCardinality(String), String),
    `host` LowCardinality(String),
    `pod_name` LowCardinality(String),
    `stream` LowCardinality(String),
    `labels` Map(LowCardinality(String), String),
    `annotations` Map(LowCardinality(String), String)
)
ENGINE = MergeTree
ORDER BY (host, pod_name, timestamp)
```

#### Kubernetes 部署

![fluent_bit_architecture.png](https://clickhouse.com/uploads/architecture_c294fb9252.png)

[之前的一篇博文](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit)详细讨论了用 Fluent Bit 采集 Kubernetes 日志到 ClickHouse 的部署。那篇聚焦的是不带 aggregator、只有 agent 的架构。总体配置仍然适用，只有几处差异用来改进 schema 并引入 aggregator。

aggregator 与 agent 的完整安装细节可以看[这里](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/fluentbit_to_fluentbit)，以及示例配置。配置上几个重要细节：

* 我们用了一个不同的 [Lua 脚本](https://github.com/ClickHouse/examples/blob/main/blog-examples/building-an-o11y-solution/fluentbit_to_fluentbit/aggregator.yaml#L291-L309) 把特定字段从 `kubernetes` 键移到根上，使它们能用于排序键。我们同时把 annotation 和 label 移到根上。这让它们可以被声明为 Map 类型，并在后面的[压缩](#compression)统计中被排除，因为它们非常稀疏。此外，这意味着我们的 `kubernetes` 列只有一层嵌套，也可以声明为 Map。
* aggregator 的 output 在 [URI 中指定使用 async_inserts](https://github.com/ClickHouse/examples/blob/main/blog-examples/building-an-o11y-solution/fluentbit_to_fluentbit/aggregator.yaml#L348)。我们把它与 [5 秒的 flush interval](https://github.com/ClickHouse/examples/blob/main/blog-examples/building-an-o11y-solution/fluentbit_to_fluentbit/aggregator.yaml#L264) 结合。在我们的示例中不指定 `wait_for_async_insert=1`，但可以按需作为参数追加。

#### 数据

用一个简单查询就能确认日志数据正在被插入：

```sql
SELECT *
FROM fluent.fluent_logs
LIMIT 1
FORMAT Vertical


Row 1:
──────
timestamp:   2023-01-05 13:11:36.452730318
log:         2023.01.05 13:11:36.452588 [ 41 ] {} <Debug> RaftInstance: Receive a append_entries_request message from 1 with LastLogIndex=298734, LastLogTerm=17, EntriesLength=0, CommitIndex=298734 and Term=17

kubernetes:  {'namespace_name':'ns-chartreuse-at-71','container_hash':'609927696493.dkr.ecr.us-west-2.amazonaws.com/clickhouse-keeper@sha256:e9efecbef9498dea6ddc029a8913dc391c49c7d0b776cb9b1c767cdb1bf15489',...}
host:        ip-10-1-3-9.us-west-2.compute.internal
pod_name:    c-chartreuse-at-71-keeper-2
stream:      stderr
labels:      {'controller-revision-hash':..}
```

## 互操作性以及如何选一套栈 {#interoperability-and-choosing-a-stack}

前面的示例假设 agent 与 aggregator 使用同一种技术。但出于组织标准，或者某个 agent 不支持特定数据类型，这样做往往不是最优、甚至根本不可能。例如，如果你在用 Open Telemetry 的各语言 agent 做链路追踪，你很可能已经部署了 OTEL Collector 作为 aggregator。这种情况下，你可能选择 Fluent Bit 作为首选的日志采集 agent（因为它在该数据类型上更成熟），但继续用 OTEL collector 作为 aggregator，以保持一致的数据模型。

幸运的是，作为更大范围 Open Telemetry 项目的一部分推广的 [OTLP 协议](https://opentelemetry.io/docs/reference/specification/protocol/)，以及对 forward 协议（Fluent Bit 偏好的通信标准）的支持，使得某些情况下可以互操作。

Vector 支持这些协议作为 source，可以作为 Fluent Bit 和 Open Telemetry Collector 的日志 aggregator。但它不支持这些协议作为 sink，使得在已经部署了 OTEL collector 或 Fluent Bit 的环境中把它作为 agent 部署很困难。注意 Vector 对于「你该把栈里哪些组件换成 Vector」有[很强的意见](https://vector.dev/docs/setup/going-to-prod/architecting/#when-vector-should-replace-agents)。

Fluent Bit 最近增加了 OTLP 的[输入](https://github.com/fluent/fluent-bit/pull/5928)和[输出](https://github.com/fluent/fluent-bit/pull/5747)支持，这有可能让它与 OTEL collector 高度互操作（后者也支持 [forward 协议作为 receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/fluentforwardreceiver)）。把 Fluent Bit 作为日志采集 agent、通过 forward 或 OTLP 协议发送给 OTEL collector，这种做法越来越流行，在 Open Telemetry 已是标准的环境里尤其如此。

注意：截至写作时，我们在 Fluent Bit 的 OTLP 输入与输出上[遇到过问题](https://github.com/fluent/fluent-bit/issues/6512#issuecomment-1366003651)，不过我们预计很快会被解决。

下面我们总结日志采集当前的兼容状态，并链接到示例 Helm 配置，其中包含已知问题的细节，用法与上面类似。**注意这只针对日志采集**。

| agent | Vector | OTEL Collector | Fluent Bit |
|-------|--------|----------------|------------|
| **aggregator** | | | |
| **Vector** | [Y ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/vector_to_vector) | [Y ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/otel_to_vector) | [Y ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/fluentbit_to_vector) |
| **OTEL Collector** | N | [Y ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/otel_to_otel) | [X ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/fluentbit_to_otel) |
| **Fluent Bit** | N | [X ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/otel_to_fluent) | [Y ✎](https://github.com/ClickHouse/examples/tree/main/blog-examples/building-an-o11y-solution/fluentbit_to_fluentbit) |

Y=支持　N=不支持　X=已知问题

当 agent 被配置为 aggregator 去接收来自另一种技术的事件时，产生的数据 schema 会与同构架构下的不一样。上面的链接展示了各自产生的 schema 示例。如果需要一致的 schema，用户可能需要使用各 agent 的转换能力。

## 压缩 {#compression}

把日志数据存在 ClickHouse 的主要好处之一是极佳的压缩率：这是列式设计与可配置 codec 的产物。下面的查询显示，在之前采集的数据上，压缩率依 aggregator 不同在 **14x 到 30x** 之间。这些都是未优化的 schema（尽管默认的 OTEL schema 是合理的），所以通过调优还能得到更高压缩。眼尖的读者会注意到我们排除了 Kubernetes label 与 annotation——Fluent Bit 与 Vector 的部署默认会加上它们，而 OTEL collector 不会（OTEL Collector 也支持，但需要[额外配置](https://pkg.go.dev/github.com/open-telemetry/opentelemetry-collector-contrib/processor/k8sattributesprocessor)）。这类数据极度稀疏，压缩效果异常好，因为大多数 annotation 只存在于一小部分 pod 上。这会扭曲压缩比（使其变高），因为多数值为空，所以我们选择排除它们——好消息是压缩后它们占的空间很小。

```sql
SELECT
    database,
    table,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (database IN ('fluent', 'vector', 'otel')) AND (name NOT LIKE '%labels%') AND (name NOT LIKE '%annotations%')
GROUP BY
    database,
    table
ORDER BY
    database ASC,
    table ASC

┌─database─┬─table───────┬─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ fluent   │ fluent_logs │ 2.43 GiB        │ 80.23 GiB         │ 33.04 │
│ otel     │ otel_logs   │ 5.57 GiB        │ 78.51 GiB         │  14.1 │
│ vector   │ vector_logs │ 3.69 GiB        │ 77.92 GiB         │ 21.13 │
└──────────┴─────────────┴─────────────────┴───────────────────┴───────┘
```

压缩率差异的原因我们会在后续文章中讨论，但即便只是第一次尝试，上面的压缩率相对其他方案也显示出巨大潜力。这些 schema 可以归一化，无论用哪个 agent 都能达到可比的压缩率，所以这些结果不应被用来比较 agent。

annotation 高压缩率的示例：

```sql
SELECT
    name,
    table,
    formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
    round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE (database IN ('fluent', 'vector', 'otel')) AND ((name LIKE '%labels%') OR (name LIKE '%annotations%'))
GROUP BY
    database,
    table,
    name
ORDER BY
    database ASC,
    table ASC

┌─name────────────────────────┬─table───────┬─compressed_size─┬─uncompressed_size─┬──ratio─┐
│ labels                      │ fluent_logs │ 2.95 MiB        │ 581.31 MiB        │ 196.93 │
│ annotations                 │ fluent_logs │ 14.97 MiB       │ 7.17 GiB          │ 490.57 │
│ kubernetes_pod_annotations  │ vector_logs │ 36.67 MiB       │ 23.97 GiB         │ 669.29 │
│ kubernetes_node_labels      │ vector_logs │ 18.67 MiB       │ 4.18 GiB          │ 229.55 │
│ kubernetes_pod_labels       │ vector_logs │ 6.89 MiB        │ 1.88 GiB          │ 279.92 │
│ kubernetes_namespace_labels │ vector_logs │ 3.91 MiB        │ 468.14 MiB        │ 119.62 │
└─────────────────────────────┴─────────────┴─────────────────┴───────────────────┴────────┘
```

我们会在后续文章中探索这一点，期间推荐先读[用 Schema 与 Codec 优化 ClickHouse](https://clickhouse.com/blog/optimize-clickhouse-codecs-compression-schema)。

## 查询与可视化日志 {#querying--visualizing-logs}

### 常用查询

日志数据实际上就是时间序列数据，ClickHouse 有大量函数可以辅助查询。我们在[最近的博客](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)中广泛覆盖了这些内容，其中大多数查询概念都适用。多数仪表盘和排查都需要按时间聚合来画时序图，然后再按服务器/pod 名或错误码过滤。下面我们的示例用 Vector 采集的日志，但它们可以改用于采集了类似字段的其他 agent 数据。

#### 按 pod 名统计随时间的日志量

这里我们按自定义间隔分组，并用 fill 补齐缺失的分组。按需调整。更多细节见我们[最近的博客](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)。

```sql
SELECT
    toStartOfInterval(timestamp, toIntervalDay(1)) AS time,
    kubernetes_pod_name AS pod_name,
    count() AS c
FROM vector.vector_logs
GROUP BY
    time,
    pod_name
ORDER BY
    pod_name ASC,
    time ASC WITH FILL STEP toIntervalDay(1)
LIMIT 5

┌────────────────time─┬─pod_name──────────────────────────────────────────┬─────c─┐
│ 2023-01-05 00:00:00 │ argocd-application-controller-0                   │  8736 │
│ 2023-01-05 00:00:00 │ argocd-applicationset-controller-745c6c86fd-vfhzp │     9 │
│ 2023-01-05 00:00:00 │ argocd-notifications-controller-54495dd444-b824r  │ 15137 │
│ 2023-01-05 00:00:00 │ argocd-repo-server-d4787b66b-ksjps                │  2056 │
│ 2023-01-05 00:00:00 │ argocd-server-58dd79dbbf-wbthh                    │     9 │
└─────────────────────┴───────────────────────────────────────────────────┴───────┘

5 rows in set. Elapsed: 0.270 sec. Processed 15.62 million rows, 141.97 MB (57.76 million rows/s., 524.86 MB/s.)
```

#### 某个 pod 在特定时间窗口内的日志

```sql
SELECT
    timestamp,
    kubernetes_pod_namespace AS namespace,
    kubernetes_pod_name AS pod,
    kubernetes_container_name AS container,
    message
FROM vector.vector_logs
WHERE (kubernetes_pod_name = 'argocd-application-controller-0') AND ((timestamp >= '2023-01-05 13:40:00.000') AND (timestamp <= '2023-01-05 13:45:00.000'))
ORDER BY timestamp DESC
LIMIT 2
FORMAT Vertical

Row 1:
──────
timestamp: 2023-01-05 13:44:41.516
namespace: argocd
pod:       argocd-application-controller-0
container: application-controller
message:   W0105 13:44:41.516636       1 warnings.go:70] policy/v1beta1 PodSecurityPolicy is deprecated in v1.21+, unavailable in v1.25+

Row 2:
──────
timestamp: 2023-01-05 13:44:09.515
namespace: argocd
pod:       argocd-application-controller-0
container: application-controller
message:   W0105 13:44:09.515884       1 warnings.go:70] policy/v1beta1 PodSecurityPolicy is deprecated in v1.21+, unavailable in v1.25+

2 rows in set. Elapsed: 0.219 sec. Processed 1.94 million rows, 21.59 MB (8.83 million rows/s., 98.38 MB/s.)
```

#### 查询 Map 类型 {#querying-the-map-type}

上面很多 agent 产生的 schema 相似，并且都用 Map 数据类型存放 Kubernetes annotation 与 label。如果要对这些列做过滤或查询，用户可以使用 [map 记法](https://clickhouse.com/docs/en/guides/developer/working-with-json/json-other-approaches#using-maps)访问嵌套键，也可以使用 ClickHouse 专门的 [map 函数](https://clickhouse.com/docs/en/sql-reference/functions/tuple-map-functions/)。

```sql
SELECT
    kubernetes_pod_labels['statefulset.kubernetes.io/pod-name'] AS statefulset_pod_name,
    count() AS c
FROM vector.vector_logs
WHERE statefulset_pod_name != ''
GROUP BY statefulset_pod_name
ORDER BY c DESC
LIMIT 10

┌─statefulset_pod_name────────┬──────c─┐
│ c-snow-db-40-keeper-2       │ 587961 │
│ c-coral-cy-94-keeper-0      │ 587873 │
│ c-ivory-es-35-keeper-2      │ 587331 │
│ c-feldspar-hh-33-keeper-2   │ 587169 │
│ c-steel-np-64-keeper-2      │ 586828 │
│ c-fuchsia-qe-86-keeper-2    │ 583358 │
│ c-canary-os-78-keeper-2     │ 546849 │
│ c-salmon-sq-90-keeper-1     │ 544693 │
│ c-claret-tk-79-keeper-2     │ 539923 │
│ c-chartreuse-at-71-keeper-1 │ 538370 │
└─────────────────────────────┴────────┘

10 rows in set. Elapsed: 0.343 sec. Processed 16.98 million rows, 3.15 GB (49.59 million rows/s., 9.18 GB/s.)

// use groupArrayDistinctArray to list all pod label keys
SELECT groupArrayDistinctArray(mapKeys(kubernetes_pod_annotations))
FROM vector.vector_logs
LIMIT 10

['clickhouse.com/chi','clickhouse.com/namespace','release','app.kubernetes.io/part-of','control-plane-id','controller-revision-hash','app.kubernetes.io/managed-by','clickhouse.com/replica','kind','chart','heritage','cpu-request','memory-request','app.kubernetes.io/version','app','clickhouse.com/ready','clickhouse.com/shard','clickhouse.com/settings-version','control-plane','name','app.kubernetes.io/component','updateTime','clickhouse.com/app','role','pod-template-hash','app.kubernetes.io/instance','eks.amazonaws.com/component','clickhouse.com/zookeeper-version','app.kubernetes.io/name','helm.sh/chart','k8s-app','statefulset.kubernetes.io/pod-name','clickhouse.com/cluster','component','pod-template-generation']
```

#### 找出包含特定字符串的日志所在的 pod

对日志行做模式匹配可以通过 ClickHouse 的[字符串与正则](https://clickhouse.com/docs/en/sql-reference/functions/string-search-functions)函数实现，如下所示：

```sql
SELECT
    kubernetes_pod_name,
    count() AS c
FROM vector.vector_logs
WHERE message ILIKE '% error %'
GROUP BY kubernetes_pod_name
ORDER BY c DESC
LIMIT 5

┌─kubernetes_pod_name──────────────────────────────────────────┬───c─┐
│ falcosidekick-ui-redis-0                                     │ 808 │
│ clickhouse-operator-clickhouse-operator-helm-dc8f5789b-lb88m │  48 │
│ argocd-repo-server-d4787b66b-ksjps                           │  37 │
│ kube-metric-forwarder-7df6d8b686-29bd5                       │  22 │
│ c-violet-sg-87-keeper-1                                      │  22 │
└──────────────────────────────────────────────────────────────┴─────┘

5 rows in set. Elapsed: 0.578 sec. Processed 18.02 million rows, 2.79 GB (31.17 million rows/s., 4.82 GB/s.)
```

#### 用正则找出有问题的 pod

```sql
SELECT
    kubernetes_pod_name,
    arrayCompact(extractAll(message, 'Cannot resolve host \\((.*)\\)')) AS cannot_resolve_host
FROM vector.vector_logs
WHERE match(message, 'Cannot resolve host')
LIMIT 5
FORMAT PrettyCompactMonoBlock

┌─kubernetes_pod_name─────┬─cannot_resolve_host──────────────────────────────────────────────────────────────────────────┐
│ c-violet-sg-87-keeper-0 │ ['c-violet-sg-87-keeper-1.c-violet-sg-87-keeper-headless.ns-violet-sg-87.svc.cluster.local'] │
│ c-violet-sg-87-keeper-0 │ ['c-violet-sg-87-keeper-2.c-violet-sg-87-keeper-headless.ns-violet-sg-87.svc.cluster.local'] │
│ c-violet-sg-87-keeper-0 │ ['c-violet-sg-87-keeper-1.c-violet-sg-87-keeper-headless.ns-violet-sg-87.svc.cluster.local'] │
│ c-violet-sg-87-keeper-0 │ ['c-violet-sg-87-keeper-2.c-violet-sg-87-keeper-headless.ns-violet-sg-87.svc.cluster.local'] │
│ c-violet-sg-87-keeper-0 │ ['c-violet-sg-87-keeper-1.c-violet-sg-87-keeper-headless.ns-violet-sg-87.svc.cluster.local'] │
└─────────────────────────┴──────────────────────────────────────────────────────────────────────────────────────────────┘

5 rows in set. Elapsed: 0.690 sec. Processed 18.04 million rows, 2.76 GB (26.13 million rows/s., 3.99 GB/s.)
```

### 优化性能

上述 agent 产生的数据上的查询性能，主要取决于建表时定义的排序键。这些键应匹配你典型的工作流和访问模式。确保你在工作流中经常用来过滤的列出现在 `ORDER BY` 声明中。这些列的顺序还应考虑它们各自的基数，以确保 ClickHouse 能用上最优的过滤算法。多数情况下按[基数递增的顺序](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-multiple/#generic-exclusion-search-algorithm)排列列。对日志来说，这通常意味着把服务器或 pod 名放最前，然后是时间戳；但同样取决于你打算怎么过滤。**超过 3–4 列**的键通常不推荐，收益很小。应该考虑用[为 ClickHouse 查询加速](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes)和[在 ClickHouse 中处理时间序列数据](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)中讨论的其他手段。

Map 类型在本文的许多 schema 中都很常见。这个类型要求值与键类型相同——对 Kubernetes label 足够。要注意，查询 Map 类型的子键时，整个父列都会被加载。如果 map 有很多键，这会带来明显的查询代价。如果你需要频繁查询某个特定键，考虑把它移到根上作为专用列。

注意我们目前发现，OTEL collector 的默认表 schema 与排序键在数据集变大后会让某些查询变得昂贵，尤其当你的访问模式与键不匹配时。用户应针对自己的工作流评估 schema，并提前建表以避免这个问题。

OTEL schema 提供了用分区配合 TTL 管理数据的启发。这对日志数据尤其相关——日志通常只需要保留几天，之后就可以删除。注意分区对查询性能可以是正面也可以是负面的：如果多数查询只命中单个分区，查询性能可能改善；反过来，如果查询通常命中多个分区，性能可能下降。

最后，即使你的访问模式偏离了排序键，ClickHouse 中的线性扫描也极快，使大多数查询仍然可用。后续文章会更详细地探讨如何为日志优化 schema 与排序键。

### 可视化工具

我们目前推荐用 Grafana 配合[官方 ClickHouse 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)来可视化与探索日志数据。[之前的文章](https://clickhouse.com/blog/visualizing-data-with-grafana)和[视频](https://www.youtube.com/watch?v=Ve-VPDxHgZU)已经深入探索过这个插件。

我们[之前用 Fluent Bit 的那篇博文](https://clickhouse.com/blog/kubernetes-logs-to-clickhouse-fluent-bit#visualizingthekubernetesdata)演示了在 Grafana 中可视化来自 Kubernetes 的日志数据。这个仪表盘可以从[这里](https://grafana.com/grafana/dashboards/17284)下载并[导入 Grafana](https://grafana.com/docs/grafana/v9.0/dashboards/export-import/)，如下所示——注意仪表盘 id `17284`。把它适配到特定 agent 的选择留给读者。

![dashboard-grafana-k8-logs.gif](https://clickhouse.com/uploads/dashboard_grafana_k8_logs_238ae799b5.gif)

该仪表盘的只读版本在[这里](https://snapshots.raintank.io/dashboard/snapshot/yz0rOGp68hwiFN5dTz1syFY2Gd2D097z?orgId=2)。

## 结论 {#conclusion}

这篇博文展示了如何通过组合各种 agent 与技术，轻松地把日志采集并存储到 ClickHouse。虽然我们用现代 Kubernetes 架构来演示，这些工具同样适用于更传统的自管理服务器或容器编排系统。我们也涉及了查询、可能的互操作方式以及其中的挑战。作为延伸阅读，我们鼓励用户探索本文之外的话题，例如 agent 如何处理队列、反压，以及它们承诺的投递保证。我们会在[后续文章](https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse)中探讨这些话题，并把指标与链路数据加入我们的 ClickHouse 实例，之后还会探索 schema 如何优化、以及如何用生命周期特性管理数据。

---

## 总结

- **统一进一条管道**：日志在 ClickHouse 里就是「一行一个事件 + 时间戳」，和时序数据同构；因此不需要为日志单独引入一套存储，压缩率（实测 14x–33x）和 SQL 分析能力可以同时拿到。
- **规模决定架构**：小规模 agent-only（DaemonSet）够用，但频繁 flush 会产生大量小 part；大规模必须加 aggregator，把富化、schema 统一、攒批与可靠投递集中起来，同时减少对业务服务的影响。
- **协议决定性能**：OTEL Collector 走 native 协议（配合官方 Go 客户端），Vector 走 HTTP + JSON，Fluent Bit 只有通用 HTTP。协议层级越低性能越好，但 HTTP 的好处是调试简单、把处理下推给 ClickHouse。
- **投递语义要显式选择**：Fluent Bit 的 HTTP output 不做批处理，必须靠大 flush interval 或异步插入；`wait_for_async_insert=1` 把确认点移到 part 落盘，代价是吞吐，建议按「能不能丢日志」来选而不是按压测数字选。
- **稀疏字段用 Map，常用字段提到根上**：Kubernetes label / annotation 用 Map 避免列爆炸，但查 Map 子键会读整列，频繁访问的键应物化为根列或加入排序键。
- **schema 就是访问模式的镜像**：`ORDER BY` 决定压缩率与过滤效率，按基数递增排列，控制在 3–4 列以内；偏离排序键的查询仍可用，因为 ClickHouse 的线性扫描足够快。
