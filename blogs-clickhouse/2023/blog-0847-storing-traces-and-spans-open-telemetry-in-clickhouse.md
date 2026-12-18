# 用 ClickHouse 构建可观测性方案 —— 第 2 篇：链路追踪

> 原文标题：Building an Observability Solution with ClickHouse - Part 2 - Traces
> 原文链接：https://clickhouse.com/blog/storing-traces-and-spans-open-telemetry-in-clickhouse
> 发布日期：2023-03-28

---

## 核心要点

- trace 数据可以看成「一行一个 span」的宽表，因此它和日志一样只是实时分析问题；用 ClickHouse 存链路，demo 数据集压缩比为 **9.72x**（132.98 GiB → 13.68 GiB）。
- 开启 ClickHouse exporter 只需在 OTEL Collector 里加一个 exporter 配置：`endpoint`、`database`、`ttl_days`、`traces_table_name`，配合 `batch` processor（5s 或 100,000 行）即可。
- 默认 schema 的 `ORDER BY (ServiceName, SpanName, toUnixTimestamp(Timestamp), TraceId)` 只对「先按服务名过滤」的查询友好；排序键之后的条件会迅速失效。
- exporter 会自动建一张物化视图 `otel_traces_trace_id_ts`，按 TraceId 汇总 `min(Start)`/`max(End)`；实测它只把 TraceId 查询从 **0.197s** 优化到 **0.110s**，因为 `Timestamp` 只是排序键第三位。
- Map 类型的属性列访问是「读整列」的：`ResourceAttributes['host.name']` 这类查询代价高，高频键应 `MATERIALIZED` 成根列（`HostName` 压缩比高达 **561x**）。
- 参数化视图 `trace_view(trace_id = '…')` 能把一长串 `arrayMap` 样板 SQL 收进视图，这是让 Grafana Trace Panel 可用的关键。

## 导读

这是 ClickHouse 可观测性系列的第二篇，主角是链路追踪。它要回答的是：span 这种「树形结构、行式存储」的数据该怎么落表、OTEL Collector 默认给的 schema 好在哪差在哪、以及为什么按 TraceId 查一条完整链路会这么贵。作者 fork 了官方 OpenTelemetry Demo 并改成写 ClickHouse，用 2,000 虚拟用户跑 24 小时生成的数据给出实测数字，最后用 Grafana 的 Trace Panel 做可视化。读完你会知道哪几个 schema 决策值得自己重建表、哪几个优化（物化视图）其实收益有限。

---

## 引言

在 ClickHouse，我们把[可观测性视为又一个实时分析问题](https://clickhouse.com/resources/engineering/observability-cost-optimization-playbook)。作为高性能实时分析数据库，ClickHouse 被用于许多场景，包括[时间序列](https://clickhouse.com/blog/working-with-time-series-data-and-functions-ClickHouse)数据的实时分析。场景的多样性推动了大量[分析函数](https://clickhouse.com/docs/en/sql-reference/functions/)的产生，它们能帮助查询绝大多数数据类型。这些查询能力加上极高的压缩率，正让越来越多的用户把 ClickHouse 用于存储可观测性数据。这类数据有三种常见形态：日志、指标、链路追踪。本文是[可观测性系列](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry)的第二篇，我们探索 trace 数据如何被采集、存储与查询。

本文聚焦用 [OpenTelemetry](https://clickhouse.com/engineering-resources/opentelemetry-otel) 采集 trace 数据并存入 ClickHouse。与 Grafana 结合、再加上 [ClickHouse 插件](https://github.com/grafana/clickhouse-datasource/pull/329)近期的进展，trace 可以很容易地被可视化，并与日志、指标结合，在发现和诊断问题时深入理解系统的行为与性能。

我们尽量保证示例可复现。虽然本文聚焦数据采集与可视化的基础，也包含了一些 schema 优化的建议。为了演示，我们 fork 了[官方 OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/)，加上对 ClickHouse 的支持，并附带一个开箱即用的 Grafana 仪表盘用于可视化 trace。

## 什么是 Trace？

遥测是系统发出的关于自身行为的数据，形态可以是日志、指标和链路追踪。一条 trace 记录请求（由应用或最终用户发出）在多服务架构（如微服务和 serverless 应用）中传播时走过的路径。单条 trace 由多个 span 组成，每个 span 是一个工作单元或操作。span 提供一个操作的细节，主要是耗时，以及[其他元数据](https://opentelemetry.io/docs/concepts/signals/traces/#attributes)和相关的日志消息。这些 span 以树形结构按层级关联：第一个 span 是根，覆盖整条 trace 从开始到结束；在这个根以及后续每个 span 之下，捕获子操作。沿着树向下走，我们能看到构成上一层级的子操作与步骤，从而对原始请求所做的工作获得越来越细的上下文。下图展示了这一点：

![traces_concept.png](https://clickhouse.com/uploads/traces_concept_4908965e1c.png)

这些 trace 与指标、日志结合后，对于洞察系统行为、发现与解决问题可以起到关键作用。

## 什么是 OpenTelemetry？

OpenTelemetry 项目是一个与厂商无关的开源框架，由 SDK、API 和组件构成，允许采集、转换并发送可观测性数据到后端。具体来说，它包括几个主要部分：

* 一套关于指标、日志和 trace 该如何采集与存储的**规范与约定**。这包括对各语言 agent 的建议，以及基于 [protobuf](https://protobuf.dev/) 的 OpenTelemetry Line Protocol (OTLP) 完整规范。它通过完整描述客户端-服务端接口与消息格式，使数据能在服务之间传输。
* **各语言的库与 SDK**，用于埋点、生成、采集与导出可观测性数据。这对 trace 数据的采集尤其相关。
* 用 Golang 写的 **OTEL Collector**，提供与厂商无关的接收、处理和导出可观测性数据的实现。OTEL Collector 通过支持多种输入格式（如 Prometheus 和 OTLP）和广泛的导出目标（包括 ClickHouse），提供一个集中式处理网关。

总结来说，OpenTelemetry 统一了日志、指标和 trace 的采集。重要的是，它不负责把这些数据存进[可观测性后端](https://clickhouse.com/engineering-resources/top-opentelemetry-compatible-platforms/)——这正是 ClickHouse 登场的地方！

## 为什么选 ClickHouse？

trace 数据通常表示为一张表、每个 span 一行，因此完全可以看作又一个实时分析问题。除了为这类数据提供高压缩率，ClickHouse 还提供丰富的 SQL 接口以及[额外的分析函数](https://clickhouse.com/docs/en/sql-reference/aggregate-functions/reference)，让查询 trace 变得轻而易举。配合 Grafana，用户就有了一种[极具成本效益的存储与可视化 trace 的方式](https://clickhouse.com/blog/breaking-free-from-rising-observability-costs-with-open-cost-efficient-architectures)。其他存储也可能提供相近的压缩水平，但 ClickHouse 的独特之处在于把它与世界最快的分析数据库的低延迟查询结合在一起。事实上，正是这些特性让 ClickHouse 成为许多商业可观测性方案的首选后端：[Signoz.io](https://signoz.io/)、[Highlight.io](https://www.highlight.io/)、[qryn](https://qryn.metrico.in)、[BetterStack](https://betterstack.com/press/series-a/)，以及像 [Uber](https://www.uber.com/en-ES/blog/logging/)、[Cloudflare](https://blog.cloudflare.com/http-analytics-for-6m-requests-per-second-using-clickhouse/)、[Gitlab](https://about.gitlab.com/handbook/engineering/development/ops/monitor/observability/#how-are-we-currently-using-clickhouse) 这样自建大规模可观测性平台的团队。

## 埋点库

最流行的语言都有对应的埋点库。它们既提供代码的自动埋点（利用应用/服务的框架来捕获最常见的指标与 trace 数据），也提供手动埋点技术。自动埋点通常够用，但后者允许用户对自己的特定代码部分做可能更细致的埋点——捕获应用特有的指标与 trace 信息。

对本文而言，我们只关心 trace 信息的捕获。[OpenTelemetry demo 应用是一个微服务架构](https://opentelemetry.io/docs/demo/architecture/)，包含许多相互依赖的服务，每个服务用不同语言实现，为使用者提供参考。下面这个简单示例展示了对一个 Python Flask API 的埋点，用于采集 trace 数据：

```python
# These are the necessary import declarations
from opentelemetry import trace

from random import randint
from flask import Flask, request

# Acquire a tracer
tracer = trace.get_tracer(__name__)

app = Flask(__name__)

@app.route("/rolldice")
def roll_dice():
	return str(do_roll())

def do_roll():
	# This creates a new span that's the child of the current one
	with tracer.start_as_current_span("do_roll") as rollspan:
    	res = randint(1, 6)
    	rollspan.set_attribute("roll.value", res)
    	return res
```

对每个库的详细讲解远超本文范围，我们建议用户阅读[自己语言的相关文档](https://opentelemetry.io/docs/instrumentation/)。

## OTEL Collector

OTEL collector 接受来自可观测性数据源的数据（例如埋点库发出的 trace 数据），处理这些数据，并导出到目标后端。OTEL Collector 也能通过支持多种输入格式（如 Prometheus 和 OTLP）和广泛的导出目标（包括 ClickHouse），提供一个集中式处理网关。

Collector 使用 pipeline 的概念。pipeline 可以是 logs、metrics 或 traces 类型，由一个 receiver、一个 processor 和一个 exporter 组成。

![otel_collector.png](https://clickhouse.com/uploads/otel_collector_fef083663e.png)

这套架构中的 [receiver](https://opentelemetry.io/docs/collector/configuration/#receivers) 充当 OTEL 数据的输入，可以是拉模式也可以是推模式。虽然可以走多种协议，来自埋点库的 trace 数据会通过 [OTLP](https://opentelemetry.io/docs/reference/specification/protocol/) 经 gRPC 或 HTTP 推送。[Processor](https://opentelemetry.io/docs/collector/configuration/#processors) 随后对这些数据提供过滤、攒批与富化能力。最后，exporter 通过推或拉把数据发到后端目的地。在我们的场景里，我们会把数据推给 ClickHouse。

注意，虽然它更常被用作 gateway/aggregator、承担攒批与重试等任务，collector 也可以作为 agent 部署——这对日志采集很有用，上一篇已经讲过。OTLP 是 OpenTelemetry 在 gateway 与 agent 实例之间通信的数据标准，可走 gRPC 或 HTTP。对 trace 采集而言，collector 就简单地作为 gateway 部署，如下图所示：

![otel_architecture.png](https://clickhouse.com/uploads/otel_architecture_248c22ed3a.png)

注意高负载环境可以采用更复杂的架构。我们推荐这个[讨论各种可能性的优秀视频](https://www.youtube.com/watch?v=WhRrwSHDBFs)。

![trace 落进 ClickHouse 的路径：SDK 以 OTLP 推给 Collector，Collector 以 native 协议攒批写入 otel_traces，物化视图另行维护每个 TraceId 的起止时间。](/images/posts/clickhouse/blog-0847-storing-traces-and-spans-open-telemetry-in-clickhouse/01-flow.svg)

### ClickHouse 支持

ClickHouse 在 OTEL exporter 中通过[社区贡献](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter)支持，支持日志、链路追踪与指标。与 ClickHouse 的通信通过官方 Go 客户端，走优化过的 native 格式和协议。使用 OpenTelemetry Collector 之前，用户应考虑以下几点：

* agent 使用的 ClickHouse 数据模型与 schema 是**硬编码**的。截至写作时，无法更改所用的类型或 codec。缓解办法是在部署连接器之前先建好表，从而强制你的 schema。
* exporter 并不随 OTEL 核心发行版分发，而是通过 `contrib` 镜像作为扩展提供。实际含义是：任何 HELM chart 里都要用正确的 Docker 镜像。更精简的部署可以[构建自定义 collector 镜像](https://opentelemetry.io/docs/collector/custom-collector/)，只包含所需组件。
* 从 0.74 版本起，如果数据库名不是 `default`（demo 的 fork 用的就是 `default`），用户应在部署前先在 ClickHouse 中建好数据库。

  ```sql
    CREATE DATABASE otel
   ```

* exporter 处于 alpha 阶段，用户应遵循 [OpenTelemetry 给出的建议](https://github.com/open-telemetry/opentelemetry-collector#alpha)。

## 示例应用

![otel_demo.png](https://clickhouse.com/uploads/otel_demo_ab40c40d7f.png)

[OpenTelemetry 提供了一个 demo 应用](https://opentelemetry.io/ecosystem/demo/)，给出 OpenTelemetry 实施的实际示例。这是一个分布式微服务架构，支撑一个卖望远镜的网店。这个电商用例便于产生大量简单易懂的服务，例如推荐、支付、货币换算。店面承受负载生成器的压力，使每个已埋点的服务都产生日志、trace 和指标。这个 demo 既为实践者提供了用自己熟悉的语言学习埋点的真实示例，也让厂商能展示他们与自家可观测性后端的 OpenTelemetry 集成。本着这个精神，我们[fork 了这个应用](https://github.com/clickHouse/opentelemetry-demo)并做了必要改动，把 trace 数据存入 ClickHouse。

![otel_demo_architecture_4c2b4164ce.png](https://clickhouse.com/uploads/otel_demo_architecture_4c2b4164ce.png)

注意上面架构中使用的语言之多，以及处理支付、推荐等操作的组件数量。建议用户[查看代码](https://github.com/open-telemetry/opentelemetry-demo/tree/main/src)，找到自己偏好语言对应的服务。由于存在作为 gateway 的 collector，没有对任何埋点代码做改动。这种架构上的分离正是 OpenTelemetry 的明显好处之一——只要改动 collector 里的目标 exporter，就能换后端。

### 本地部署

demo 为每个服务使用一个 Docker 容器。可以用 `docker compose` 并按照[官方文档](https://opentelemetry.io/docs/demo/docker-deployment/)中的步骤部署，把原始仓库替换成 ClickHouse 的 fork。

```bash
git clone https://github.com/ClickHouse/opentelemetry-demo.git
cd opentelemetry-demo/
docker compose up --no-build
```

我们[修改了 docker-compose 文件](https://github.com/ClickHouse/opentelemetry-demo/blob/main/docker-compose.yml#L685-L694)，加入一个 ClickHouse 实例用于存储数据，对其他服务以 `clickhouse` 这个名字可见。

### 用 Kubernetes 部署

demo 可以按[官方说明](https://opentelemetry.io/docs/demo/kubernetes-deployment/)很容易地部署到 Kubernetes。我们建议拷贝 [values 文件](https://github.com/open-telemetry/opentelemetry-helm-charts/blob/main/charts/opentelemetry-demo/values.yaml)并修改 [collector 配置](https://github.com/open-telemetry/opentelemetry-helm-charts/blob/185ac3ab0b3b8c83de5f6b0fa14bc6eea2607d1e/charts/opentelemetry-demo/values.yaml#L603-L660)。一个把所有 span 发送到 ClickHouse Cloud 实例的示例 values 文件可以在[这里](https://gist.github.com/gingerwizard/f63c1c809d895937fa5929ab6c7c654d#file-values-yaml-L603-L662)找到。下载后用修改过的 helm 命令部署即可，例如：

```bash
helm install -f values.yaml my-otel-demo open-telemetry/opentelemetry-demo
```

### 接入 ClickHouse

本文只聚焦导出 trace。虽然日志与指标也可以存入 ClickHouse，但为简单起见我们使用默认配置。日志默认未启用，指标被发送到 Prometheus。

要把 trace 数据发给 ClickHouse，我们必须通过文件 [`otel-config-extras.yaml`](https://github.com/ClickHouse/opentelemetry-demo/blob/main/src/otelcollector/otelcol-config-extras.yml) 添加自定义的 OTEL Collector 配置。它会与[主配置](https://github.com/ClickHouse/opentelemetry-demo/blob/main/src/otelcollector/otelcol-config.yml)合并，覆盖已有的声明。新增配置如下：

```yaml
exporters:
 clickhouse:
   endpoint: tcp://clickhouse:9000?dial_timeout=10s&compress=lz4
   database: default
   ttl_days: 3
   traces_table_name: otel_traces
   timeout: 5s
   retry_on_failure:
     enabled: true
     initial_interval: 5s
     max_interval: 30s
     max_elapsed_time: 300s

processors:
 batch:
   timeout: 5s
   send_batch_size: 100000

service:
 pipelines:
   traces:
     receivers: [otlp]
     processors: [spanmetrics, batch]
     exporters: [logging, clickhouse]
```

这里的主要改动是把 ClickHouse 配置为 exporter。几个关键设置：

* `endpoint` 设置指定 ClickHouse 的主机与端口。注意通信走 TCP（端口 9000）。安全连接应使用 9440 并加 `secure=true` 参数，例如 `'clickhouse://<username>:<password>@<host>:9440?secure=true'`。也可以改用 `dsn` 参数。注意这里我们连接的主机是 `clickhouse`，也就是加入本地部署 docker 镜像的那个 clickhouse 容器。可以随意改这个地址，例如指向一个 ClickHouse Cloud 集群。
* `ttl_days` —— 通过 TTL 特性控制 ClickHouse 中的数据保留期。见下文「Schema」一节。

我们的 traces pipeline 使用 OTLP receiver 接收来自埋点库的 trace 数据。这个 pipeline 随后把数据传给两个 processor：

* [batch processor](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/batchprocessor/README.md) 负责确保 INSERT 最多每 5 秒发生一次，或当批次达到 100k 行时发生。这保证插入被高效攒批。
* [spanmetrics](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/spanmetricsprocessor) processor。它从 trace 数据中聚合请求、错误与指标，转发给 metrics pipeline。我们会在之后关于指标的文章里用到它。

## Schema

部署完成后，我们可以用对 `otel_traces` 表的一个简单 SELECT 确认 trace 数据正在被发送到 ClickHouse。这张表是所有 span 发送的目标主表。注意我们通过 `clickhouse-client` 访问容器（它应该已在宿主机的默认 9000 端口上暴露）。

```sql
SELECT *
FROM otel_traces
LIMIT 1
FORMAT Vertical

Row 1:
──────
Timestamp:      	2023-03-20 18:04:35.081853291
TraceId:        	06cabdd45e7c3c0172a8f8540e462045
SpanId:         	b65ebde75f6ae56f
ParentSpanId:   	20cc5cb86c7d4485
TraceState:
SpanName:       	oteldemo.AdService/GetAds
SpanKind:       	SPAN_KIND_SERVER
ServiceName:    	adservice
ResourceAttributes: {'telemetry.auto.version':'1.23.0','os.description':'Linux 5.10.104-linuxkit','process.runtime.description':'Eclipse Adoptium OpenJDK 64-Bit Server VM 17.0.6+10','service.name':'adservice','service.namespace':'opentelemetry-demo','telemetry.sdk.version':'1.23.1','process.runtime.version':'17.0.6+10','telemetry.sdk.name':'opentelemetry','host.arch':'aarch64','host.name':'c97f4b793890','process.executable.path':'/opt/java/openjdk/bin/java','process.pid':'1','process.runtime.name':'OpenJDK Runtime Environment','container.id':'c97f4b7938901101550efbda3c250414cee6ba9bfb4769dc7fe156cb2311735e','os.type':'linux','process.command_line':'/opt/java/openjdk/bin/java -javaagent:/usr/src/app/opentelemetry-javaagent.jar','telemetry.sdk.language':'java'}
SpanAttributes: 	{'thread.name':'grpc-default-executor-1','app.ads.contextKeys':'[]','net.host.name':'adservice','app.ads.ad_request_type':'NOT_TARGETED','rpc.method':'GetAds','net.host.port':'9555','net.sock.peer.port':'37796','rpc.service':'oteldemo.AdService','net.transport':'ip_tcp','app.ads.contextKeys.count':'0','app.ads.count':'2','app.ads.ad_response_type':'RANDOM','net.sock.peer.addr':'172.20.0.23','rpc.system':'grpc','rpc.grpc.status_code':'0','thread.id':'23'}
Duration:       	218767042
StatusCode:     	STATUS_CODE_UNSET
StatusMessage:
Events.Timestamp:   ['2023-03-20 18:04:35.145394083','2023-03-20 18:04:35.300551833']
Events.Name:    	['message','message']
Events.Attributes:  [{'message.id':'1','message.type':'RECEIVED'},{'message.id':'2','message.type':'SENT'}]
Links.TraceId:  	[]
Links.SpanId:   	[]
Links.TraceState:   []
Links.Attributes:   []
```

每一行代表一个 span，其中有些也是根 span。有几个关键字段，基本理解它们就能构造出有用的查询。trace 元数据的完整描述见[这里](https://opentelemetry.io/docs/concepts/signals/traces/)：

* **TraceId** —— Trace Id 表示该 Span 所属的那条 trace。
* **SpanId** —— 一个 Span 的唯一 Id。
* **ParentSpanId** —— 该 Span 父 span 的 id。这允许构造出 trace 的调用历史。对根 span 为空。
* **SpanName —— 操作名**
* **[SpanKind](https://opentelemetry.io/docs/reference/specification/trace/api/#spankind)** —— span 创建时，其 Kind 是 Client、Server、Internal、Producer 或 Consumer 之一。这个 Kind 向追踪后端提示 trace 应如何被组装，实际上描述了该 Span 与其子、父的关系。
* **ServiceName** —— span 来源服务的名字，例如 Adservice。
* **[ResourceAttributes](https://opentelemetry.io/docs/concepts/signals/traces/#attributes)** —— 键值对，包含可用于标注 Span 的元数据，携带它所追踪操作的上下文信息。例如这里可能包含 Kubernetes 信息（pod 名）或主机相关的值。注意我们的 schema 通过 Map 类型强制键和值都是 String。
* **SpanAttributes** —— 额外的 span 级属性，例如 `thread.id`。
* **Duration** —— Span 的持续时间，单位纳秒。
* **[StatusCode](https://opentelemetry.io/docs/concepts/signals/traces/#attributes)** —— 取值 UNSET、OK 或 ERROR。当应用代码中存在已知错误（如异常）时会被设为后者。
* **[Events*](https://opentelemetry.io/docs/concepts/signals/traces/#span-events)** —— 虽然可能不适合放在仪表盘总览里，但这些会让应用开发者感兴趣。可以把它理解成 Span 上的结构化注解，通常用于标记 Span 期间一个有意义的单点时刻，例如页面变为可交互。`Events.Timestamp`、`Events.Name` 和 `Events.Attributes` 可用来重建完整事件——注意这依赖数组位置对应。
* **[Links*](https://opentelemetry.io/docs/concepts/signals/traces/#span-links)** —— 它们表示与另一个 span 的松散关系。例如，可能作为这次特定操作的结果而执行的异步操作；一个因请求操作而排队的处理任务可能就是合适的 span link。开发者可以在这里把第一条 trace 的最后一个 Span 链接到第二条 trace 的第一个 Span，从而建立因果关联。在 ClickHouse schema 中，我们同样依赖 Array 类型以及 `Links.TraceId`、`Links.SpanId`、`Links.Attributes` 这几列的位置对应。

注意 collector 对 schema 有强主张，包括强制特定的 codec。这些对一般情况是合理选择，但也让用户无法通过 collector 配置按需调优。想修改 codec 或 `ORDER BY` 键以适配[特定访问模式](https://clickhouse.com/docs/en/guides/improving-query-performance/sparse-primary-indexes/sparse-primary-indexes-intro)的用户，应提前建好表。

```sql
CREATE TABLE otel_traces
(
	`Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	`TraceId` String CODEC(ZSTD(1)),
	`SpanId` String CODEC(ZSTD(1)),
	`ParentSpanId` String CODEC(ZSTD(1)),
	`TraceState` String CODEC(ZSTD(1)),
	`SpanName` LowCardinality(String) CODEC(ZSTD(1)),
	`SpanKind` LowCardinality(String) CODEC(ZSTD(1)),
	`ServiceName` LowCardinality(String) CODEC(ZSTD(1)),
	`ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`SpanAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
	`Duration` Int64 CODEC(ZSTD(1)),
	`StatusCode` LowCardinality(String) CODEC(ZSTD(1)),
	`StatusMessage` String CODEC(ZSTD(1)),
	`Events.Timestamp` Array(DateTime64(9)) CODEC(ZSTD(1)),
	`Events.Name` Array(LowCardinality(String)) CODEC(ZSTD(1)),
	`Events.Attributes` Array(Map(LowCardinality(String), String)) CODEC(ZSTD(1)),
	`Links.TraceId` Array(String) CODEC(ZSTD(1)),
	`Links.SpanId` Array(String) CODEC(ZSTD(1)),
	`Links.TraceState` Array(String) CODEC(ZSTD(1)),
	`Links.Attributes` Array(Map(LowCardinality(String), String)) CODEC(ZSTD(1)),
	INDEX idx_trace_id TraceId TYPE bloom_filter(0.001) GRANULARITY 1,
	INDEX idx_res_attr_key mapKeys(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_res_attr_value mapValues(ResourceAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_span_attr_key mapKeys(SpanAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_span_attr_value mapValues(SpanAttributes) TYPE bloom_filter(0.01) GRANULARITY 1,
	INDEX idx_duration Duration TYPE minmax GRANULARITY 1
)
ENGINE = MergeTree
PARTITION BY toDate(Timestamp)
ORDER BY (ServiceName, SpanName, toUnixTimestamp(Timestamp), TraceId)
TTL toDateTime(Timestamp) + toIntervalDay(3)
SETTINGS index_granularity = 8192, ttl_only_drop_parts = 1
```

除了 TTL（见下文），关于这个 schema 还有几个重要观察：

* schema 中的 **ORDER BY** 子句决定[数据在磁盘上如何排序与存储](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)。它还控制[稀疏索引的构建](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes)，最重要的是直接影响压缩水平与查询性能。当前的 `(ServiceName, SpanName, toUnixTimestamp(Timestamp), TraceId)` 子句按从右到左的顺序排列数据，并针对「先按 ServiceName 过滤」的查询做优化。对排在后面的列做过滤会越来越无效。如果你的访问模式因诊断工作流不同而不同，可能需要修改这个顺序和所用的列。这样做时请参考最佳实践，确保[键被最优利用](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#the-primary-index-is-used-for-selecting-granules)。
* **PARTITION BY** —— 这个子句导致数据在磁盘上物理分离。虽然对高效删除数据有用（见下文 TTL），但它可能对查询性能[有正面也有负面影响](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)。基于分区表达式 `toDate(Timestamp)`，即按天分区，针对最新数据的查询（例如最近 24 小时）会受益。跨多个分区/天的查询（只有当你把保留期扩展到默认 3 天以上才可能出现）则可能反而受损。如果你把数据保留期扩展到数月或数年，或者访问模式需要覆盖更宽的时间范围，考虑换一个表达式，例如在 TTL 为一年的情况下按周分区。
* **Map** —— 上面 schema 中属性大量使用 Map 类型。之所以选择它，是因为这里的键是动态的、应用特有的。Map 类型的灵活性在这里很有用，但有代价：访问某个 map 键需要把整列读取并加载。因此访问 map 的键比该键是根上的显式列时代价更高——尤其当 map 很大、键很多时。性能差异取决于 map 的大小，但可能相当可观。为解决这个问题，用户应把频繁查询的 map 键值对[物化](https://clickhouse.com/docs/en/sql-reference/statements/create/table#materialized)为根上的列。这些[物化列](https://clickhouse.com/docs/en/sql-reference/statements/create/table#materialized)会在 INSERT 时从对应的 map 值填充，从而可被快速访问。下面我们展示一个示例，把 Map 列 `ResourceAttributes` 中的键 `host.name` 物化到根列 `Host`：

   ```sql
   CREATE TABLE otel_traces
   (
       `Timestamp` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
       `HostName` String MATERIALIZED ResourceAttributes['host.name'],
       `ResourceAttributes` Map(LowCardinality(String), String) CODEC(ZSTD(1)),
        ....
   )
   ENGINE = MergeTree
   PARTITION BY toDate(Timestamp)
   ORDER BY (ServiceName, SpanName, toUnixTimestamp(Timestamp), TraceId)
   TTL toDateTime(Timestamp) + toIntervalDay(3)
   ```

   另一种方式是在数据已经插入、访问模式也已明确之后回头补做：

   ```sql
   ALTER TABLE otel_traces ADD COLUMN HostName String MATERIALIZED ResourceAttributes['host.name'];

   ALTER TABLE otel_traces MATERIALIZE COLUMN HostName;
   ```

   这个过程需要一次 mutation，它可能[很吃 I/O，应谨慎安排](https://clickhouse.com/docs/en/cloud/bestpractices/avoid-mutations)。Map 类型还要求值类型一致——在我们的场景里是 String。类型信息的丢失可能需要在查询时做转换。此外，用户应了解访问 map 键所需的语法——见「查询 Trace」一节。

* **Bloom 过滤器** —— 为弥补限制性的 ORDER BY 键，schema 创建了几个[跳数 bloom 索引](https://clickhouse.com/docs/en/guides/improving-query-performance/skipping-indexes)。它们用于加速按 trace id、或按属性的 map / 键做过滤的查询。一般来说，当主键与目标列/表达式之间存在强相关，或某个值在数据中非常稀疏时，二级索引才是有效的。这确保在应用匹配该表达式的过滤条件时，磁盘上[有合理概率不含目标值的 granule](https://clickhouse.com/docs/en/optimize/skipping-indexes) 可以被跳过。对我们这个特定 schema，TraceId 应该非常稀疏、并与主键的 ServiceName 相关；同样，属性键和值会与主键的 ServiceName 和 SpanName 列相关。总体而言我们认为这些是 Bloom 过滤器的良好候选。TraceId 索引非常有效，但其他几个尚未在真实负载下验证，因此在有证据之前可能只是过早优化。我们会在后续文章中评估这个模型的可扩展性，敬请关注！

### TTL

通过 collector 参数 `ttl_days`，用户可以通过 ClickHouse 的 TTL 功能控制数据过期。这个值体现在表达式 `TTL toDateTime(Timestamp) + toIntervalDay(3)` 中，默认是 3。比这更老的数据会由异步后台进程删除。TTL 的更多细节见[这里](https://clickhouse.com/blog/using-ttl-to-manage-data-lifecycles-in-clickhouse)。

上面的 schema 用 [PARTITION BY](https://clickhouse.com/docs/en/engines/table-engines/mergetree-family/mergetree/#partition-by) 配合 TTL。具体来说，配合参数 `ttl_only_drop_parts=1`，这允许一天的数据被高效删除。如前所述，这[对查询可能有正面也可能有负面影响](https://medium.com/datadenys/using-partitions-in-clickhouse-3ea0decb89c4)。

### Trace Id 物化视图

除了主表，ClickHouse exporter 还会创建一个[物化视图](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)。物化视图是一种特殊的触发器：数据插入目标表时，它存储某个 SELECT 查询的结果。这个目标表可以用聚合来汇总数据，形成针对特定查询优化的格式。在 exporter 的场景中，创建的是下面这个视图：

```sql
CREATE MATERIALIZED VIEW otel_traces_trace_id_ts_mv TO otel_traces_trace_id_ts
(
	`TraceId` String,
	`Start` DateTime64(9),
	`End` DateTime64(9)
) AS
SELECT
	TraceId,
	min(Timestamp) AS Start,
	max(Timestamp) AS End
FROM otel_traces
WHERE TraceId != ''
GROUP BY TraceId
```

这个物化视图执行 `GROUP BY TraceId`，并为每个 id 找出最大与最小时间戳。它对插入 `otel_traces` 的每个数据块（可能数百万行）执行。汇总后的数据进而被插入目标表 `otel_traces_trace_id_ts`。下面展示这张表的部分行及其 schema：

```sql
SELECT *
FROM otel_traces_trace_id_ts
LIMIT 5

┌─TraceId──────────────────────────┬─────────────────────────Start─┬───────────────────────────End─┐
│ 000040cf204ee714c38565dd057f4d97 │ 2023-03-20 18:39:44.064898664 │ 2023-03-20 18:39:44.066019830 │
│ 00009bdf67123e6d50877205680f14bf │ 2023-03-21 07:56:30.185195776 │ 2023-03-21 07:56:30.503208045 │
│ 0000c8e1e9f5f910c02a9a98aded04bd │ 2023-03-20 18:31:35.967373056 │ 2023-03-20 18:31:35.968602368 │
│ 0000c8e1e9f5f910c02a9a98aded04bd │ 2023-03-20 18:31:36.032750972 │ 2023-03-20 18:31:36.032750972 │
│ 0000dc7a6d15c638355b33b3c6a8aaa2 │ 2023-03-21 00:31:37.075681536 │ 2023-03-21 00:31:37.247680719 │
└──────────────────────────────────┴───────────────────────────────┴───────────────────────────────┘

5 rows in set. Elapsed: 0.009 sec.


CREATE TABLE otel_traces_trace_id_ts
(
	`TraceId` String CODEC(ZSTD(1)),
	`Start` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	`End` DateTime64(9) CODEC(Delta(8), ZSTD(1)),
	INDEX idx_trace_id TraceId TYPE bloom_filter(0.01) GRANULARITY 1
)
ENGINE = MergeTree
ORDER BY (TraceId, toUnixTimestamp(Start))
TTL toDateTime(Start) + toIntervalDay(3)
```

如上所示，目标表 `otel_traces_trace_id_ts` 用 `(TraceId,toUnixTimestamp(Start))` 作为 `ORDER BY` 键。这使用户能快速确定某条 trace 的时间范围。

> 我们在下文「查询 Trace」中探索这个物化视图的价值，但发现它在加速更大范围、执行 TraceId 查找的查询方面作用有限。不过它确实提供了一个很好的入门示例，用户可以从中获得启发。

用户可能希望扩展或修改这个物化视图。例如，可以把 `ServiceName` 数组加入物化视图的聚合和目标表，以便快速确定一条 trace 涉及哪些服务。这可以通过在部署 collector 之前预先建好表与物化视图来实现，或者[在创建后修改视图与表](https://clickhouse.com/docs/en/sql-reference/statements/alter/view#alter-live-view-statement)。用户也可以给主表挂新的物化视图，以满足其他访问模式的需求。更多细节见[我们最近的博客](https://clickhouse.com/blog/using-materialized-views-in-clickhouse)。

最后，上述能力也可以[用 projection](https://clickhouse.com/blog/clickhouse-faster-queries-with-projections-and-primary-indexes) 实现。虽然 projection 不提供物化视图的全部能力，但它们直接包含在表定义中。与物化视图不同，projection 是原子更新的、与主表保持一致，ClickHouse 在查询时会自动选择最优版本。

## 查询 Trace

[exporter 的文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/clickhouseexporter/README.md#traces)提供了一些很好的入门查询。需要更多启发的用户可以参考我们下面展示的仪表盘中的[那些查询](https://gist.github.com/gingerwizard/dbc250063933d76462faf117b4d56b9a)。查询 trace 时几个重要概念：

* 在主表 `otel_traces` 上做 TraceId 查找，尽管有 bloom 过滤器，仍可能很昂贵。如果你需要下钻到某条特定 trace，可以（如上所述）用 `otel_traces_trace_id_ts` 表确定该 trace 的时间范围。然后把这个时间范围作为附加过滤条件应用到 `otel_traces` 表，后者在 ORDER BY 键中包含时间戳。如果再把 ServiceName 作为过滤条件（虽然这会限制为特定服务的 span），查询还能进一步优化。比较下面两个查询变体及其各自耗时，两者都返回某条 trace 关联的 span。

   只用 `otel_traces` 表：

   ```sql
   SELECT
           Timestamp,
	   TraceId,
	   SpanId,
	   SpanName
   FROM otel_traces
   WHERE TraceId = '0f8a2c02d77d65da6b2c4d676985b3ab'
   ORDER BY Timestamp ASC

   50 rows in set. Elapsed: 0.197 sec. Processed 298.77 thousand rows, 17.39 MB (1.51 million rows/s., 88.06 MB/s.)
   ```

   当利用 `otel_traces_trace_id_ts` 表并用得到的时间做过滤：

   ```sql
   WITH '0f8a2c02d77d65da6b2c4d676985b3ab' AS trace_id,
       (
	      SELECT min(Start)
	      FROM otel_traces_trace_id_ts
    	   WHERE TraceId = trace_id
       ) AS start,
       (
    	   SELECT max(End) + 1
    	   FROM otel_traces_trace_id_ts
    	   WHERE TraceId = trace_id
       ) AS end
   SELECT  Timestamp,
       TraceId,
       SpanId,
       SpanName
   FROM otel_traces
   WHERE (TraceId = trace_id) AND (Timestamp >= start) AND (Timestamp <= end)
   ORDER BY Timestamp ASC

   50 rows in set. Elapsed: 0.110 sec. Processed 225.05 thousand rows, 12.78 MB (2.05 million rows/s., 116.52 MB/s.)
   ```

   这里我们的数据量很小（约 2 亿 span、125GB 数据），所以绝对耗时和差异都不大。虽然我们预计在更大数据集上差异会扩大，但测试表明这个物化视图只带来中等程度的加速（注意读取行数差异很小）——这并不意外，因为 `Timestamp` 列在 `otel_traces` 表的 `ORDER BY` 中是第三个键，所以最多只能用于[通用排除搜索](https://clickhouse.com/docs/en/optimize/sparse-primary-indexes#generic-exclusion-search-algorithm)。而 `otel_traces` 表本身已经从 bloom 过滤器中显著受益。[对两个查询差异的完整 `EXPLAIN`](https://gist.github.com/gingerwizard/8749e42fbe51509a4bea33017fdd4b4f) 显示过滤后读取的 granule 数量差异很小。因此我们认为，在多数情况下把这个物化视图与查询复杂度的增加放在一起权衡，它属于不必要的优化，尽管部分用户在性能关键场景下可能会觉得它有用。后续文章中我们会探索用 projection 加速按 TraceId 查找的可能性。

> 💡 **译注**：这里值得停一下，因为它揭示的是「物化视图不一定加速」的典型情形。物化视图能帮上忙，前提是它的排序键与你查询的过滤列对应；而这里查询要的形状是「给定 TraceId，按 Timestamp 排序取全部 span」，主表已经有 TraceId 的 bloom 过滤，瓶颈并不在找不到那批 granule，而在过滤之后仍要读一批带时间戳的数据。物化视图只提供了时间范围，无法替主表做裁剪，所以省下的 87ms 主要来自更窄的过滤窗口而非索引命中。判断一个物化视图该不该建，先看它能否改变「扫描 granule 的数量级」，而不只是「少扫几个」。

* collector 对属性使用 Map 数据类型。用户可以用 [map 记法](https://clickhouse.com/docs/en/sql-reference/data-types/map)访问嵌套键，也可以使用 ClickHouse 专门的 [map 函数](https://clickhouse.com/docs/en/sql-reference/functions/tuple-map-functions#map)来过滤或查询这些列。如前所述，如果你频繁访问这些键，建议把它们物化为主表上的显式列。下面我们查询来自某个特定主机的 span，按小时和服务的语言分组，为每个桶计算 span 耗时的分位数——[这在任何问题诊断中都有用](https://opentelemetry.io/docs/demo/scenarios/recommendation-cache/)。

   ```sql
   SELECT
	   toStartOfHour(Timestamp) AS hour,
	   count(*),
	   lang,
	   avg(Duration) AS avg,
	   quantile(0.9)(Duration) AS p90,
	   quantile(0.95)(Duration) AS p95,
	   quantile(0.99)(Duration) AS p99
   FROM otel_traces
   WHERE (ResourceAttributes['host.name']) = 'bcea43b12a77'
   GROUP BY
	   hour,
	   ResourceAttributes['telemetry.sdk.language'] AS lang
   ORDER BY hour ASC
  ```

   找出可用于查询的 map 键可能很困难——尤其当应用开发者加了自定义元数据时。使用[聚合组合器函数](https://clickhouse.com/blog/aggregate-functions-combinators-in-clickhouse-for-arrays-maps-and-states#working-with-aggregation-states)，下面这个查询可以列出 `ResourceAttributes` 列中的键。按需适配到其他列，例如 `SpanAttributes`。

   ```sql
   SELECT groupArrayDistinctArray(mapKeys(ResourceAttributes)) AS `Resource Keys`
   FROM otel_traces
   FORMAT Vertical

   Row 1:
   ──────
   Resource Keys:    ['telemetry.sdk.name','telemetry.sdk.language','container.id','os.name','os.description','process.pid','process.executable.name','service.namespace','telemetry.auto.version','os.type','process.runtime.description','process.executable.path','host.arch','process.runtime.version','process.runtime.name','process.command_args','process.owner','host.name','service.instance.id','telemetry.sdk.version','process.command_line','service.name','process.command','os.version']

   1 row in set. Elapsed: 0.330 sec. Processed 1.52 million rows, 459.89 MB (4.59 million rows/s., 1.39 GB/s.)
   ```

## 用 Grafana 可视化与诊断

我们推荐用 Grafana 配合[官方 ClickHouse 插件](https://grafana.com/grafana/plugins/grafana-clickhouse-datasource/)来可视化与探索 trace 数据。[之前的文章](https://clickhouse.com/blog/visualizing-data-with-grafana)和[视频](https://www.youtube.com/watch?v=Ve-VPDxHgZU)已经深入探索过这个插件。最近我们增强了插件，允许用 [Trace Panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/traces/) 可视化 trace。它既可作为可视化类型使用，也可作为[Explore](https://grafana.com/docs/grafana/latest/explore/trace-integration/) 里的组件使用。这个面板对列有[严格的命名与类型要求](https://grafana.com/docs/grafana/latest/explore/trace-integration/#data-api)，遗憾的是写作时它与 OTEL 规范并不一致。下面这个查询会产生让 trace 在 Trace 可视化中正确渲染所需的响应：

```sql
WITH
	'ec4cff3e68be6b24f35b4eef7e1659cb' AS trace_id,
	(
    	SELECT min(Start)
    	FROM otel_traces_trace_id_ts
    	WHERE TraceId = trace_id
	) AS start,
	(
    	SELECT max(End) + 1
    	FROM otel_traces_trace_id_ts
    	WHERE TraceId = trace_id
	) AS end
SELECT
	TraceId AS traceID,
	SpanId AS spanID,
	SpanName AS operationName,
	ParentSpanId AS parentSpanID,
	ServiceName AS serviceName,
	Duration / 1000000 AS duration,
	Timestamp AS startTime,
	arrayMap(key -> map('key', key, 'value', SpanAttributes[key]), mapKeys(SpanAttributes)) AS tags,
	arrayMap(key -> map('key', key, 'value', ResourceAttributes[key]), mapKeys(ResourceAttributes)) AS serviceTags
FROM otel_traces
WHERE (TraceId = trace_id) AND (Timestamp >= start) AND (Timestamp <= end)
ORDER BY startTime ASC
```

![grafana_trace_34d527cf86.png](https://clickhouse.com/uploads/grafana_trace_34d527cf86.png)

利用 Grafana 的[变量](https://grafana.com/docs/grafana/latest/dashboards/variables/)和[数据链接](https://grafana.com/docs/grafana/latest/panels-visualizations/configure-data-links/)，用户可以构建复杂的工作流，让可视化可以被交互式过滤。下面这个仪表盘包含几个可视化：

* 服务请求量的总览，堆叠条形图
* 每个服务的 99 分位延迟，多折线图
* 每个服务的错误率，条形图
* 按 traceId 聚合的 trace 列表——这里的服务是 span 链上的第一个
* 一个 Trace Panel，在我们过滤到某条特定 trace 时填充

这个仪表盘给我们提供了围绕错误与性能的基础诊断能力。OpenTelemetry demo 有[现成的场景](https://opentelemetry.io/docs/demo/scenarios/)，用户可以开启服务上的特定问题。其中一个场景涉及[推荐服务的内存泄漏](https://opentelemetry.io/docs/demo/scenarios/recommendation-cache/)。没有指标，我们无法完成整个问题解决流程，但可以找出有问题的 trace。如下所示：

![grafana_trace_66c848f8e5.gif](https://clickhouse.com/uploads/grafana_trace_66c848f8e5.gif)

这个仪表盘现在[已随插件打包](https://github.com/grafana/clickhouse-datasource/pull/336)，并[随 demo 提供](https://github.com/ClickHouse/opentelemetry-demo/blob/main/src/grafana/provisioning/dashboards/general/otel-traces-clickhouse.json)。

## 使用参数化视图

上面的查询可能相当复杂。例如注意我们不得不使用 `arrayMap` 函数来确保属性被正确组织。我们本可以把这项工作推迟到查询时的[物化列或默认列](https://clickhouse.com/docs/en/sql-reference/statements/create/table#materialized)，从而简化查询。但那仍然需要大量 SQL。在 Explore 视图中可视化一条 trace 时，这可能格外繁琐。

为简化查询语法，ClickHouse 提供参数化视图。参数化视图与普通视图类似，但可以用不会被立即解析的参数创建。这些视图可以与表函数一起使用：把视图名作为函数名，参数值作为函数参数。这能极大减少最终用户在 ClickHouse 中需要写的语法。下面我们创建一个视图，接受一个 trace id 并返回 Trace View 所需的结果。虽然参数化视图对 CTE 的支持[最近才加入](https://github.com/ClickHouse/ClickHouse/pull/48065)，但下面我们用的是前面那个更简单的查询：

```sql
CREATE VIEW trace_view AS
SELECT
	TraceId AS traceID,
	SpanId AS spanID,
	SpanName AS operationName,
	ParentSpanId AS parentSpanID,
	ServiceName AS serviceName,
	Duration / 1000000 AS duration,
	Timestamp AS startTime,
	arrayMap(key -> map('key', key, 'value', SpanAttributes[key]), mapKeys(SpanAttributes)) AS tags,
	arrayMap(key -> map('key', key, 'value', ResourceAttributes[key]), mapKeys(ResourceAttributes)) AS serviceTags
FROM otel_traces
WHERE TraceId = {trace_id:String}
```

要运行这个视图，只需传一个 trace id，例如：

```sql
SELECT *
FROM trace_view(trace_id = '1f12a198ac3dd502d5201ccccad52967')
```

这能显著降低查询 trace 的复杂度。下面我们用 [Explore 视图](https://grafana.com/docs/grafana/latest/explore/)查询某条特定 trace。注意需要把 `Format` 设为 `Trace` 才能触发 trace 渲染：

![trace_explore_e103da50d9.gif](https://clickhouse.com/uploads/trace_explore_e103da50d9.gif)

参数化视图最适合用在常见工作负载上——用户执行需要即席分析的常见任务，例如检查某条特定 trace。

## 压缩

ClickHouse 存储 trace 数据的好处之一是压缩率高。用下面的查询可以看到，我们对这个 demo 产生的 trace 数据达到 **9x–10x** 的压缩率。这个数据集是在 2,000 个虚拟用户、24 小时的压力下运行 demo 产生的，用的是提供的[负载生成器服务](https://opentelemetry.io/docs/demo/services/load-generator/)。我们已把这个数据集公开。可以按[这里的步骤](https://gist.github.com/gingerwizard/1b8755a86621fd492bbd28cfab84603c)插入。为托管这份数据，我们推荐 [ClickHouse Cloud 的开发服务](https://clickhouse.cloud/signUp)（16GB、两核），对这个规模的数据集绰绰有余。

```sql
SELECT
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'otel_traces'
ORDER BY sum(data_compressed_bytes) DESC

┌─compressed_size─┬─uncompressed_size─┬─ratio─┐
│ 13.68 GiB       │ 132.98 GiB        │  9.72 │
└─────────────────┴───────────────────┴───────┘

1 row in set. Elapsed: 0.003 sec.

SELECT
	name,
	formatReadableSize(sum(data_compressed_bytes)) AS compressed_size,
	formatReadableSize(sum(data_uncompressed_bytes)) AS uncompressed_size,
	round(sum(data_uncompressed_bytes) / sum(data_compressed_bytes), 2) AS ratio
FROM system.columns
WHERE table = 'otel_traces'
GROUP BY name
ORDER BY sum(data_compressed_bytes) DESC

┌─name───────────────┬─compressed_size─┬─uncompressed_size─┬───ratio─┐
│ ResourceAttributes │ 2.97 GiB        │ 78.49 GiB         │   26.43 │
│ TraceId            │ 2.75 GiB        │ 6.31 GiB          │    2.29 │
│ SpanAttributes     │ 1.99 GiB        │ 22.90 GiB         │   11.52 │
│ SpanId             │ 1.68 GiB        │ 3.25 GiB          │    1.94 │
│ ParentSpanId       │ 1.35 GiB        │ 2.74 GiB          │    2.02 │
│ Events.Timestamp   │ 1.02 GiB        │ 3.47 GiB          │     3.4 │
│ Timestamp          │ 955.77 MiB      │ 1.53 GiB          │    1.64 │
│ Duration           │ 619.43 MiB      │ 1.53 GiB          │    2.53 │
│ Events.Attributes  │ 301.09 MiB      │ 5.12 GiB          │   17.42 │
│ Links.TraceId      │ 36.52 MiB       │ 1.60 GiB          │   44.76 │
│ Events.Name        │ 22.92 MiB       │ 248.91 MiB        │   10.86 │
│ Links.SpanId       │ 17.77 MiB       │ 34.49 MiB         │    1.94 │
│ HostName           │ 8.32 MiB        │ 4.56 GiB          │  561.18 │
│ StatusCode         │ 1.11 MiB        │ 196.80 MiB        │  177.18 │
│ StatusMessage      │ 1.09 MiB        │ 219.08 MiB        │  201.86 │
│ SpanName           │ 538.55 KiB      │ 196.82 MiB        │  374.23 │
│ SpanKind           │ 529.98 KiB      │ 196.80 MiB        │  380.25 │
│ ServiceName        │ 529.09 KiB      │ 196.81 MiB        │   380.9 │
│ TraceState         │ 138.05 KiB      │ 195.93 MiB        │ 1453.35 │
│ Links.Attributes   │ 11.10 KiB       │ 16.23 MiB         │ 1496.99 │
│ Links.TraceState   │ 1.71 KiB        │ 2.03 MiB          │ 1218.44 │
└────────────────────┴─────────────────┴───────────────────┴─────────┘

20 rows in set. Elapsed: 0.003 sec.
```

我们会在本系列的后续文章中探索 schema 优化以及如何进一步提高这个压缩率。

## 后续工作

当前 ClickHouse Exporter 处于 alpha 阶段，这个状态反映了它发布不久、成熟度有限。虽然我们计划在这个 exporter 上投入，但已经识别出一些挑战与可能的改进：

* **Schema** —— schema 中包含一些可能属于过早的优化。bloom 过滤器对某些负载可能没必要。如下所示，它们占用空间（约占总数据量的 1%）。

   ```sql
   SELECT
    formatReadableSize(sum(secondary_indices_compressed_bytes)) AS compressed_size,
    formatReadableSize(sum(secondary_indices_uncompressed_bytes)) AS uncompressed_size
   FROM system.parts
   WHERE (table = 'otel_traces') AND active

   ┌─compressed_size─┬─uncompressed_size─┐
   │ 425.54 MiB      │ 1.36 GiB          │
   └─────────────────┴───────────────────┘
   ```

   我们发现 `TraceId` 列上的过滤器是有效的，值得加入 schema。这似乎抵消了物化视图的大部分好处——后者为额外的查询与维护复杂度带来的价值存疑。不过它提供了一个很好的示例，说明物化视图可以如何被用来加速查询。我们还没有足够证据证明其他 bloom 过滤器的价值，建议用户自行实验。

* **高内存** —— 我们发现 OTEL collector 非常耗内存。在前面的配置中，我们用 [batch processor](https://github.com/open-telemetry/opentelemetry-collector/blob/main/processor/batchprocessor/README.md) 在 5 秒后或批次达到 100,000 行时把数据发给 ClickHouse。虽然这优化了 ClickHouse 插入并符合[最佳实践](https://clickhouse.com/docs/en/cloud/bestpractices/bulk-inserts)，但在高负载下会非常吃内存——[采集日志](https://clickhouse.com/blog/storing-log-data-in-clickhouse-fluent-bit-vector-open-telemetry)时尤其如此。可以通过减小 flush 时间或批次大小来缓解。注意这需要调优，因为它可能导致 [ClickHouse 中 part 过度累积](https://clickhouse.com/docs/knowledgebase/exception-too-many-parts)。或者，用户也可以改用[异步插入](https://clickhouse.com/docs/en/cloud/bestpractices/asynchronous-inserts)来发送数据。这会减小批次大小，但 exporter 中只支持通过 HTTP 使用。要启用，在 exporter 配置里用 `connection_params`，例如：

   ```yaml
   connection_params:
    	async_insert: 1
    	wait_for_async_insert: 0
  ```

   注意这对 ClickHouse 的插入效率不如前者。

* **端到端投递** —— 我们目前没有看到对端到端投递保证的支持，也就是说应用 SDK 会在 Collector 收到 trace 时就认为发送成功。如果 OTEL Collector 崩溃，当前在内存中的批次会丢失。这可以通过减小批次大小来缓解（见上）。不过，如果需要更高的投递保证，用户也可以考虑涉及 Kafka 的替代架构（见 [receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/kafkareceiver) 与 [exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/kafkaexporter)）或等价的持久化队列。我们还没有探索[近期推出的持久化队列特性](https://github.com/open-telemetry/opentelemetry-collector/tree/main/exporter/exporterhelper#persistent-queue)，它处于 alpha 阶段，承诺改善韧性。

* **扩展性** —— 上面的部署只用一个 collector。在高流量生产环境中，用户很可能需要在负载均衡器后面部署多个 collector。OTEL collector 通过 [Trace Id/Service Name 负载均衡 exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/loadbalancingexporter/README.md) 支持这一点，它确保同一条 trace 的 span 被转发到同一个 collector。注意我们同样没有对 agent 做任何调优，也没有测量它们的资源开销——建议用户在生产部署前自行调研或实测。我们计划在后续文章中探索这些话题。

* **采样** —— 我们当前的实现会把所有数据都存入 ClickHouse。虽然 ClickHouse 提供了出色的压缩，但我们理解用户会希望采用[采样技术](https://opentelemetry.io/blog/2022/tail-sampling/)。这允许只存储一部分 trace，从而降低硬件需求。要意识到这[会让扩展更复杂](https://opentelemetry.io/blog/2022/tail-sampling/#limitations-of-opentelemetry)。我们会在后续文章中讨论。

## 结论

这篇博文展示了如何用 OpenTelemetry 把 trace 轻松采集并存储到 ClickHouse。我们 fork 了 OpenTelemetry demo 以支持 ClickHouse，涉及了用 Grafana 查询与可视化的技巧，并指出了一些降低查询复杂度的方法以及这个项目未来的工作。作为延伸阅读，我们鼓励用户探索本文之外的话题，例如 OTEL collector 如何大规模部署、如何处理反压与投递保证。我们会在后续文章中探讨这些话题，并把指标数据加入我们的 ClickHouse 实例，之后还会探索 schema 如何优化、以及如何用生命周期特性管理数据。

---

## 总结

- **建表决策比采集决策更重要**：OTEL Collector 的默认 schema 能开箱即用，但 `ORDER BY` 硬编码为 `(ServiceName, SpanName, toUnixTimestamp(Timestamp), TraceId)`，只对「先按服务名过滤」的诊断流程友好。如果你的排查习惯是先按 pod / 主机再按时间，就应该预先建表并把这几个键改掉。
- **物化视图不是万能加速器**：`otel_traces_trace_id_ts` 实测只把查询从 0.197s 降到 0.110s，因为它只能缩小时间窗口，无法改变主表扫描的 granule 数量级；判断是否值得建，要看它能否改变扫描量级。
- **Map 属性列按「读整列」计价**：`ResourceAttributes['host.name']` 会加载整列，高频键用 `MATERIALIZED ... ResourceAttributes['host.name']` 提成根列收益极大（`HostName` 压缩比 561x，且可进排序键）；补做的 `MATERIALIZE COLUMN` 是一次 mutation，要谨慎排期。
- **参数化视图是可用性手段，不是性能手段**：`trace_view(trace_id = '…')` 把 `arrayMap` 样板收进视图，让 Explore 里的一条 trace 查询从几十行 SQL 变成一行；它省的是人写 SQL 的成本。
- **alpha 阶段的边界要清楚**：内存占用、端到端投递与水平扩展都还没有开箱方案——batch processor 攒 10 万行很吃内存，SDK 在 Collector 收到就认为发送成功，单 collector 需要靠 load-balancing exporter 才能横向扩。
- **压缩的好处会随 schema 优化继续放大**：demo 数据集做到 9.72x，其中 `ResourceAttributes`（26.43x）与物化出的 `HostName`（561x）贡献最大；文中明确说 schema 优化与 TTL 生命周期管理留到后续文章。
