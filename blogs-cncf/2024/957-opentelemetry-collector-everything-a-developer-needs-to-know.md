# OpenTelemetry Collector：开发者需要知道的一切

> 原文标题：OpenTelemetry Collector: everything a developer needs to know
> 原文链接：https://www.cncf.io/blog/2024/10/07/opentelemetry-collector-everything-a-developer-needs-to-know/
> 发布日期：2024-10-07
> 原文作者：Keval Bhogayata（Middleware）

---

## 核心要点

- Collector 由一条或多条 pipeline 组成，每条 pipeline 的固定结构是 receiver → processor → exporter，connector 扮演「既是 exporter 又是 receiver」的桥接角色。
- 一条合法的 pipeline 至少要配一个 receiver；processor 是可选的，而 receiver 支持 40 多种，包括 OTLP、Zipkin、Jaeger、Prometheus。
- 三种部署方式各有取舍：standalone（独立进程，可独享资源但看不到应用内部状态）、sidecar（每个微服务一个 Collector 实例）、agent（嵌入现有监控 Agent，最轻量）。
- Adobe 的数据量可以作为规模参照：每天 3.3 亿条唯一时间序列、3.6 TB span 数据、超过 1 PB 日志数据，2020 年从 trace 接入起步，2021 年扩展到 metrics。
- Adobe 的经验是：用 GitOps 管配置、用 OpenTelemetry Operator 做 Java 自动插桩、用 Collector 的 reduction 与自定义 processor 做数据削减与脱敏。
- 文章后半部分是 Middleware 自家平台的接入教程（MW Agent 安装、`/v1/metrics` 与 `/v1/logs` 两个注入端点），属于厂商集成步骤而非 OTel 规范。

## 导读

分布式应用里，每个微服务都在往外汇出遥测数据，把这些数据在应用进程内收集和处理既笨重又低效，还会占 CPU、抬高延迟。OpenTelemetry Collector 就是把这个职责从应用里剥离出来的那个组件。这篇文章先讲清楚 Collector 的五个组成部分（receiver、processor、exporter、connector、pipeline）和它们串起来的顺序，再给出三种部署方式的差异，最后用 Adobe 在 Open Source Summit North America 上分享的真实规模数据做佐证。读完你能判断自己的场景该用哪种部署形态，以及 Collector 在「插桩」和「后端」之间到底承担了哪些工作。

---

在由复杂、资源密集的[微服务](https://middleware.io/blog/microservices-architecture/)构成的分布式应用中——每个微服务都会产生堆积如山的遥测数据——在应用内部收集和管理遥测既笨重又低效，还可能导致 CPU 消耗和高延迟。

作为一名软件开发工程师（SDE），把这项工作交给 OpenTelemetry Collector，是应对遥测过载的理想方案。

继续读下去，你会了解 OpenTelemetry Collector 是什么、它如何工作、有哪些好处，以及它的部署方式。

## 什么是 OpenTelemetry？

[OpenTelemetry（OTel）](https://middleware.io/blog/what-is-opentelemetry/)是一个开源项目，提供一整套 API、库、SDK 和工具，用于给应用插桩，并生成、收集遥测数据（如 metrics、traces 和 logs）并将其导出到后端系统。这些后端系统可以包括[可观测性平台](https://middleware.io/)、日志系统和[链路追踪工具](https://middleware.io/blog/what-is-distributed-tracing/)。

OTel 诞生于 OpenTracing 与 OpenCensus 的合并，目标是给软件应用提供通用的可观测性插桩能力，同时为遥测数据的生成、处理和收集建立统一、厂商中立的标准。

## 什么是 OpenTelemetry Collector，它如何工作？

OpenTelemetry Collector 处理来自已插桩应用的遥测数据，在 OTel 体系中充当厂商无关的枢纽。它免除了部署多个 agent 的必要，支持多种开源格式，并能把数据导出到生态内的各类后端。

Collector 通过一条或多条 pipeline 完成遥测的接收、处理和导出。每条 pipeline 都包含 receiver、processor、exporter 和 connector。Collector 在 pipeline 内部完成过滤、聚合与转换。

我们来看一下 Collector 的架构，了解它是如何工作的：

### 给应用插桩

插桩是第一步。已插桩的应用，是指集成了 OpenTelemetry 插桩库、能够生成遥测数据的软件应用。SDE 可以手工或自动地为应用插桩。

手工插桩需要在应用中添加[可观测性](https://middleware.io/blog/observability/)代码，然后用 OTel SDK 初始化 OTel Collector、用 API 给应用代码插桩。自动插桩则是把与语言相关的 agent 挂到应用上。使用哪种 OTel agent，取决于应用的编程语言。

### Receiver

这是 OTel Collector 的第一个组件。一条 Collector pipeline 必须至少配置一个 receiver 才算合法。Receiver 负责把来自各类数据源的遥测数据摄入 OTel Collector。

它们按预先配置的格式接收遥测数据，转换成 OTel Collector 能够理解的格式，然后发送给 processor。

OpenTelemetry Collector 支持 40 多种 receiver，包括使用 OpenTelemetry Protocol（OTLP）收集遥测数据的 OTLP Receiver，以及 [Zipkin](https://zipkin.io/)、[Jaeger](https://www.jaegertracing.io/) 和 Prometheus 相关的 receiver。

> 💡 **译注**：为什么要把接收格式的转换放在 Collector 里，而不是让后端自己做？因为「谁产生数据」和「谁存储数据」的格式必然长期不一致：应用侧可能还是 Zipkin 时代的探针，后端可能只认 OTLP。如果把格式适配压到后端，每接入一种老探针就要改一次后端；放到 Collector 的 receiver 上，适配成本被收敛成一个配置项，后端永远只面对一种格式。这也是 Collector 被称为「vendor-agnostic hub」的实际含义——它把 N×M 的适配问题压成了 N+M。

### Processor

Processor 是 OpenTelemetry Collector pipeline 中可选的组件，用于对遥测数据执行特定任务。

在有配置的情况下，遥测数据会从 receiver 发送到 processor。processor 可以聚合 metrics、丰富 trace 数据，或者应用自定义的过滤规则。

Processor 可以串联起来构成一条处理链，也被用来从收集到的数据中移除用户的 PII，以满足合规要求。

OTel Collector 支持多种 processor，其中三个是：

- batch processor：在发送前对遥测数据做批处理。
- resource detection processor：收集并识别被插桩应用的资源信息。
- attribute processor：为 span、[log](https://middleware.io/product/log-monitoring/) 或 metric 添加/修改属性，便于建立上下文关联。

### Exporter

处理后的遥测数据被送往 exporter，由 exporter 以 pull 或 push 的方式把它们传送到目标后端。

SDE 可以为不同的后端配置不同的 exporter。每个 exporter 都会把遥测数据从 OTLP 格式转换成预先配置的、与后端兼容的格式。

OpenTelemetry Collector 支持多种 exporter 插件，允许 SDE 根据自身需要定制数据。

### Connector

Connector 充当遥测 pipeline 各组件之间的桥梁，让每个组件能与下一个组件通信。

Connector 同时扮演 exporter 和 receiver 的角色：它可以消费来自已插桩应用的遥测数据并做汇总，以便更快识别应用的行为问题；也可以按需消费一种格式的遥测数据（例如 exporter 出来的 traces），并产出另一种格式的数据（例如转换成 metrics 供 receiver 使用）。

Connector 还可以用来控制遥测数据路由，或者把遥测数据在[不同 pipeline](https://middleware.io/platform/observability-pipeline/) 之间复制。

简单来说：应用借助插桩库提供的工具与框架完成插桩后就产生了遥测数据；OTel Collector 随后接收这些数据（通过 receiver），执行必要的转换或过滤（通过 processor），再把它导出到各类后端。

Connector 把每个阶段连接起来，并在必要时把数据从一种遥测类型转换成另一种。

下图示意这些组件在同一条 pipeline 中的连接顺序：

{{< figure src="/images/posts/cncf/957-opentelemetry-collector-everything-a-developer-needs-to-know/01-pipeline.svg"
    caption="Collector 的 pipeline 结构：receiver 摄入并按需转换格式，processor 串联做批处理/富化/脱敏，exporter 转成后端格式发出；connector 既是上一段的 exporter 又是下一段的 receiver。" >}}

## 为什么要用 OpenTelemetry Collector？

在可观测性环境里使用 OpenTelemetry Collector 有四个重要理由。

### 简化插桩

OpenTelemetry Collector 让你能把插桩逻辑与应用分离。这简化了可观测性工作，也免去了逐个配置插桩点的复杂度。

一旦用 OpenTelemetry SDK 给应用插桩，数据收集、转换与导出就都交给 Collector 处理。这样你就能[专注于分析并从收集到的数据中获得洞察](https://middleware.io/blog/data-driven-approach-engineering/)，而不用操心数据收集与导出流程的细枝末节。

### 厂商中立

OpenTelemetry Collector 支持多种数据格式与后端，让你可以在可观测性平台或工具之间切换，而无需修改应用的插桩代码。这种互操作性与兼容性，使你更容易集成现有系统，或是在未来更换平台。

### 性能优化

Collector 在导出前通过过滤或聚合来优化遥测数据，从而减少遥测流量，让性能问题更容易被识别和[解决](https://middleware.io/product/apm/)，并提升[监控基础设施](https://middleware.io/product/infrastructure-monitoring/)的整体表现。

### 灵活性与可扩展性

OpenTelemetry Collector 提供可插拔架构，允许你按需定制和扩展其功能，例如添加或开发自己的 exporter、processor 或插件。这种灵活性使你容易把 Collector 适配到不同用例。

## 什么时候该用 OpenTelemetry Collector？

OpenTelemetry Collector 可用于多种场景。以下是一些例子：

### 分布式应用

在分布式应用中，OTel Collector 可以作为集中式组件，收集来自所有[微服务](https://middleware.io/blog/microservices-architecture/)的遥测数据，并把遥测数据导出到目标后端。

### 多语言环境

当应用使用不同编程语言时，OpenTelemetry Collector 是一致性的插桩方案。它可以用统一方式标准化跨语言的遥测数据收集，从而在整个应用栈上实现[无缝可观测性](https://middleware.io/blog/opentelemetry-observability/)。

### 遗留系统

如果你有缺乏遥测能力的遗留系统，OpenTelemetry Collector 可以在不要求对既有代码库做大幅修改的前提下，事后为它们补上可观测性。

### 高级数据处理与过滤

如果你需要做数据聚合、过滤、脱敏（masking）或转换，Collector 灵活的处理能力让你可以按需裁剪遥测数据。

### 厂商中立的插桩

如果你构建的应用需要与不同的可观测性平台或工具配合，使用 OTel Collector 可以确保厂商中立。

### 真实案例

在最近的 [Open Source Summit North America](https://thenewstack.io/how-adobe-uses-opentelemetry-collector/) 上，Chris Featherstone 与 Shubhanshu Surana 表示，他们使用 OTel Collector 来追踪公司收集的巨量可观测性数据，其中包括每天 3.3 亿条唯一时间序列的 metrics、每天 3.6 TB 的 span 数据，以及每天超过 1 PB 的日志数据。

Adobe 在 2020 年落地了 OpenTelemetry Collector，从 trace 接入起步，2021 年扩展到 metrics，并计划接入日志数据。

插桩在 Adobe 的策略中起着关键作用，重点放在自动插桩上，主要是用 OpenTelemetry 库做 [Java](https://middleware.io/blog/java-performance-monitoring/) 侧的自动插桩。团队使用了自定义扩展与 processor，并通过 GitOps 管理配置。

OTel Collector 能把数据分发到多个目的地，这种动态特性让它在 Adobe 的工具箱里赢得了「可观测性的瑞士军刀」这一称号。

Adobe 通过用 Git 做配置管理提升了运维效率，同时为基础设施用例引入了 OpenTelemetry Operator 的 Helm chart。

使用 OpenTelemetry Operator 做自动插桩显著简化了流程，让工程师可以自动给服务插桩，这被视为开发者生产力的一次明显提升。

此外，Adobe 还实现了数据管理与富化流程，以处理海量可观测性数据。OpenTelemetry Collector 中的 reduction 与自定义 processor 承担了数据富化与敏感信息剔除的工作。

Adobe 采用了一个独特的服务注册表来防止服务名冲突，确保每个服务在 tracing 后端中都有唯一标识。

在数据分发方面，OTel Collector 发挥了关键作用：把数据发送到多个导出目的地，为习惯于不同流程与库的工程团队简化了工作。

展望未来，Adobe 列出了几项关键举措。首先，聚焦提升数据质量，包括剔除不必要的数据，以及在边缘侧实施限制 span 数量的规则。

其次，在边缘对 span 做限流（rate limiting），以高效管理庞大的数据量。Adobe 预期排查问题的思路会转向 trace-first，以加快在这个复杂服务生态中定位问题的速度。

随着 Adobe 探索更深度的集成——包括 OpenTelemetry 日志库与核心应用库结合、把 OTel Collector 作为 sidecar 运行、在边缘构建 trace 采样扩展——**OpenTelemetry Collector** 依然是他们可观测性实践中不断演进的关键组件。

## OpenTelemetry Collector 的部署方式

OpenTelemetry Collector 可以用以下三种方式之一部署。

### 独立部署（Standalone）

在独立部署中，OpenTelemetry Collector 作为一个独立进程部署，由一个或多个 Collector 实例组成。

用负载均衡器在所有可用的 Collector 实例之间分发负载，以保证独立部署下遥测收集的可靠性。独立部署允许 SDE 为 Collector 分配专属资源。

它也允许对 Collector 做独立管理，便于按需更新或扩缩容。不过，这种方式让 Collector 无法完整掌握系统的状态。独立部署的 Collector 可以跑在任何主机上，也可以跑在 Docker 或 Kubernetes 这类容器化环境中。

用 OpenTelemetry 官网提供的 Docker 镜像或二进制发行版把 Collector 部署为独立进程。要通过 YAML 配置文件配置 Collector，运行下面的命令：

```
version: '3.8'

services: 
  otel-collector:
    image: otel/opentelemetry-collector
    volumes:
      - ./config.yaml:/etc/otel/config.yaml
    ports:
      - 4317:4317
```

### Sidecar 部署

在 sidecar 部署中，OpenTelemetry Collector 作为独立容器或进程，与应用一起部署。

应用中的每个[微服务](https://middleware.io/blog/microservices-architecture/)都会有一个专属的 Collector 实例，由本地主机把所有实例连接起来。Collector 直接从应用收集遥测数据，并导出到目标后端。

这种方式的一个优势是，Collector 对系统状态有更好的可见性。

通过 sidecar 部署，SDE 可以把遥测收集逻辑封装在 Collector 中，降低应用代码的复杂度。

它还在遥测收集与应用之间提供了隔离，使得增删插桩无需修改应用本身。

用下面的代码配置 sidecar 部署：

```
version: '3.8'

services: 
  my-app:
    image: my-app-image:latest
    ports:
      - 8080:8080
  otel-collector:
    image: otel/opentelemetry-collector
    volumes:
      - ./config.yaml:/etc/otel/config.yaml
    depends_on:
      - my-app
```

### Agent 部署

在 agent 部署中，**OpenTelemetry Collector** 被嵌入到已有的监控 agent 或 agent 框架里。这种部署方式提供了[统一的监控方案](https://middleware.io/platform/unified-experience/)与遥测数据收集。

agent 利用已有基础设施和监控工具来收集、导出遥测数据。这种方式整合了数据收集，降低了分别管理监控组件与遥测收集组件的复杂度。

通过扩展 agent 的配置文件，或者使用 agent 框架提供的特定配置属性来配置 Collector。

下面是一份嵌入了 OpenTelemetry Collector 的 agent 配置示例文件。

```
agent:
  collectors:
    telemetry:
      otel:
        config:
          receivers:
            otlp:
              protocols:
                grpc:
          exporters:
            jaeger:
              endpoint: http://jaeger:14268/api/traces
          processors:
            batch:
              timeout: 1s
```

下面是一段 Python 示例应用代码，演示嵌入了 OpenTelemetry Collector 的 agent 部署：

```python
from opentelemetry import trace
from opentelemetry.exporter.otlp.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# Initialize the agent with an embedded OpenTelemetry Collector
agent_config = {
    # Specify the agent configuration
    "config": ""
}

agent.init_agent(agent_config)

# Configure the OpenTelemetry SDK
provider = TracerProvider()
trace.set_tracer_provider(provider)

# Configure the OTLP exporter
exporter = OTLPSpanExporter(endpoint="http://localhost:4317")
span_processor = BatchSpanProcessor(exporter)
provider.add_span_processor(span_processor)

# Your application code here
```

**请确保你的 `config.yaml` 文件已正确配置，并根据你的具体环境调整路径、镜像名和端口。**

对于遥测收集来说，agent 部署安全、灵活且高效。可以把 agent 配置为在设定的边界内运行，以避免安全漏洞。

它们可以被配置为与其他工具协作，也可以按需定制。由于它们不运行多个 Collector 实例且非常轻量，占用的系统资源极少。

下图对比前两种部署形态：Collector 与应用的相对位置，决定了它能看见什么、能独占什么。

{{< figure src="/images/posts/cncf/957-opentelemetry-collector-everything-a-developer-needs-to-know/02-deployment.svg"
    caption="Standalone 集中收口、可独享资源，但看不到应用内部状态；Sidecar 逐 Pod 部署，可见性与隔离性最好，代价是实例数和资源开销。第三种 agent 形态则把 Collector 嵌进既有监控 Agent，最轻量但受宿主 agent 约束。" >}}

## 把 OpenTelemetry Collector 接入 Middleware

[Middleware](https://middleware.io/) 是一个 AI 驱动的监控与可观测性平台，让开发者可以对收集到的遥测数据做可视化与分析。

### 将 OTel Collector 接入 Middleware

1. 要把 OpenTelemetry Collector 接入 Middleware，请[创建账号](https://app.middleware.io/auth/register/)或登录 Middleware。

登录后你会进入统一视图仪表盘：

2. 在左下角进入安装页面，在你所在的主机基础设施上[安装 Middleware agent](https://docs.middleware.io/agent-installation/overview)（MW Agent），然后开始探索你的数据。

*MW Agent 是一个运行在你主机基础设施上的轻量软件，负责把事件和 metrics 收集并发送到 Middleware。它在系统和进程级别采集实时数据，提供关于主机性能与行为的详细洞察。*

3. 复制并运行安装命令。如果你使用 docker，运行下面的命令示例。直接从安装页面复制命令，可以确保你的 API key 和 UID 被准确填入。

> 其他环境（如 [Windows](https://docs.middleware.io/agent-installation/windows)、[Linux](https://docs.middleware.io/agent-installation/linux) 等）的安装命令请查阅我们的文档。

```
 MW_API_KEY=   MW_TARGET=https://.middleware.io:443 bash -c "$(curl -L https://install.middleware.io/scripts/docker-install.sh)"
```

4. 用下面的命令验证 MW Agent 的状态。

```
docker  ps -a --filter ancestor=ghcr.io/middleware-labs/mw-host-agent:master
```

安装成功会返回 `Up` 或 `Exited` 状态。如果安装不成功，状态会是空白。

### 配置 Middleware 的 OTel 数据注入 API

1. 使用 OpenTelemetry 与 Middleware 的数据摄入 API 配置自定义 metrics。

OpenTelemetry Ingestion API 有 metrics 和 logs 两个端点。对两个端点来说，`resource type` 属性会把摄入的数据归组到 Middleware 仪表盘与报表上的指定标签下。

2. Metrics 端点让你把自定义 metrics 发送到 Middleware 后端。要把自定义 metrics 发送到 Middleware，请向以下端点发起 POST 请求。

```
POST https://<UID>.middleware.io/v1/metrics
```

3. 进入 OpenTelemetry Metrics 页面，可以看到下面这个用 curl 把自定义 metric `swap-usage` 发送到 Middleware 的示例。

```
 curl -X POST  "https://demo.middleware.io/v1/metrics" \
-H "Accept: application.json" \
-H "Content-type: application.json" \
-d @ << EOF
{
    "resource_metrics": [
        {
            "resource": {
                "attributes": [
                    {
                        "key": "mw.account_key",
                        "value": {
                            "string_value": "xxxxxxxxxx"
                        }
                    },
                    {
                        "key": "mw.resource_type",
                        "value": {
                            "string_value": "custom"
                        }
                    }
                ]
            },
            "scope_metrics": [
                {
                    "metrics": [
                        {
                            "name": "swap-usage",
                            "description": "SWAP Usage",
                            "unit": "bytes",
                            "gauge": {
                                "data_points": [
                                    {
                                        "attributes": [
                                            {
                                                "key": "device",
                                                "value": {
                                                    "string_value": "nvme0n1p4"
                                                }
                                            }
                                        ],
                                        "start_time_unix_nano": 1673435153000000000,
                                        "time_unix_nano": 1673435153000000000,
                                        "asInt": 400500678
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
    ]
}
EOF
```

4. metrics 有两个组成部分：metadata 和 datapoint。metadata 字段是用以定义该 metric、并决定它在 Middleware 中如何呈现的属性。datapoint 字段在 `data` 属性内定义。datapoint 字段在所有 data 属性类型中都是一致的，可以是 Gauge、Sum、Histogram 或 Summary。

5. Logs 端点让你把自定义 logs 发送到 Middleware 后端。要把自定义 logs 发送到 Middleware，请向以下端点发起 POST 请求。

```
POST https://<UID>.middleware.io:443/v1/logs
```

6. 进入 OpenTelemetry Logs 页面，可以看到下面这个用 curl 把自定义 logs 发送到 Middleware 的示例。

```
curl -X POST  "https://demo.middleware.io:443/v1/logs" \
-H "Accept: application/json" \
-H "Content-type: application/json" \
-d @- << EOF
{
   "resource_logs": [
      {
         "resource": {
            "attributes": [
               {
                  "key": "mw.account_key",
                  "value": {
                     "string_value": "xxxxxxxxxx"
                  }
               },
               {
                  "key": "mw.resource_type",
                  "value": {
                     "string_value": "custom"
                  }
               },
               {
                  "key": "service_name",
                  "value": {
                     "string_value": "nginx-123"
                  }
               }
            ]
         },
         "scope_logs": [
            {
               "log_records": [
                  {
                     "severity_text": "WARN",
                     "body": {
                        "string_value": "upstream server not accepting request"
                     },
                     "severity_number": "11",
                     "attributes": [
                        {
                           "key": "server",
                           "value": {
                              "string_value": "nginx"
                           }
                        }
                     ],
                     "time_unix_nano": "1694030143000"
                  }
               ]
            }
         ]
      }
   ]
}
EOF
```

7. 进入 Middleware 应用首页，滚动到「view dashboard」并点击它，确认 metrics、traces 和 logs 都出现在统一仪表盘中。

8. 点击 Unified Dashboard：

9. 你会在 Middleware 统一仪表盘上看到自己的 metrics、logs 和 traces，具备端到端可见性。

关于 Middleware 配置的更多内容，请查阅我们的[文档](https://docs.middleware.io/docs/)。

## 关于 OpenTelemetry Collector 的最后思考

OTel Collector 简化并统一了 SDE 的可观测性职责。Middleware 则通过在一个用户友好的仪表盘中提供遥测数据的统一端到端视图，进一步提升 Collector 的效率。

这个基于 AI 的平台允许你定制遥测收集与可视化方式，确保你收集的遥测真正服务于你的具体用例。

[Middleware](https://middleware.io/) 会定期为它的 agent 更新新特性，以提升对应用性能的可观测性。[免费试用 Middleware](https://app.middleware.io/auth/register/)！

---

## 总结

- **Collector 的价值在于把「适配」从两头挪到中间**。应用只管用 SDK 产出 OTLP，后端只管收一种格式；Zipkin、Jaeger、Prometheus 这些历史格式的转换成本全部收敛到 receiver 上，这就是它能替代「一堆专用 agent」的原因。
- **pipeline 的合法性有硬约束**：至少一个 receiver 才能构成一条 pipeline，processor 可选。connector 的位置很特殊——它同时是上游的 exporter 和下游的 receiver，所以可以用来做跨 pipeline 的路由与信号转换（如 traces → metrics）。
- **三种部署形态的核心差别是「Collector 能看见什么」**：standalone 拿到的是网络边界的视图，sidecar 才拿得到单 Pod 的上下文，agent 复用宿主 agent 的采集面、最省资源但受限于宿主能力。规模变大时常见的做法是 sidecar/agent 采集 + standalone 汇聚的两级结构。
- **Adobe 的数字说明了 Collector 的真实压力点**：330M 唯一时间序列/天意味着 cardinality 是第一瓶颈，3.6 TB span/天意味着出口带宽与采样策略同样关键，1 PB 日志/天则必须靠过滤与 reduction 在 Collector 侧先削掉大部分体积。
- **本文后半段是 Middleware 的接入教程，不是 OTel 规范**。`/v1/metrics` 与 `/v1/logs` 是 Middleware 自己的摄入端点，`mw.account_key`、`mw.resource_type` 也是其私有属性；换成任何其他后端，这部分流程都要替换。
- 一句话概括：Collector 是遥测的「中间层」——它不产生数据也不存储数据，它的全部价值在于让上下游可以各自演进。
