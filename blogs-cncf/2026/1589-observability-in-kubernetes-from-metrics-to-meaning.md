# Kubernetes 中的可观测性：从指标走向理解

> 原文标题：Observability in Kubernetes: From metrics to meaning
> 原文链接：https://www.cncf.io/blog/2026/08/31/observability-in-kubernetes-from-metrics-to-meaning/
> 发布日期：2026-08-31
> 原文作者：Neel Shah（Stackgen）

---

## 核心要点

- 监控回答"系统是否超出预设阈值"，可观测性回答"我们没预料到的问题出在哪"——Kubernetes 里事故多由组件间交互产生，前者注定覆盖不全。
- 指标是入口：RED（rate、errors、duration）管服务、USE（utilization、saturation、errors）管基础设施，两者把 telemetry 对齐到事故中真正要问的问题。
- 指标只能说明"变了"，说不出"为什么"：把 request ID、user ID 这类近唯一值塞进标签，直接换来 cardinality 爆炸与查询变慢。
- 关联才产生意义：指标定位受影响服务 → trace 定位耗时的具体一跳 → 日志给出局部失败原因，这条路径把平均理解时间（mean time to understanding）压下来。
- Semantic Conventions 让 telemetry 可复用：`svc` / `service` / `app_name` 各写一套会让查询变脆，统一字段名、类型、取值才能跨系统关联。
- Profiling 是第五种信号：已知哪个服务慢、哪条请求路径受影响后，profile 才能指出是哪段代码在消耗资源。

## 导读

Kubernetes 让基础设施更可编程、更弹性，也让生产系统更难推理：负载在移动、副本在翻新、依赖在增殖，一次用户请求可能穿过 ingress、Service、队列、存储和后台 worker 才结束。文章指出，这正是仪表盘不够用的原因——指标能说明出事，却很少说明事故从哪开始、影响半径多大。作者沿着"指标 → 日志 → trace → semantic conventions → Collector → profiling"这条成熟度阶梯，用可运行的 Python 与 PrometheusRule 示例说明每种信号各自负责回答什么问题。读完你会拿到一条可复用的排障路径，以及一组让 telemetry 真正可关联的设计原则。

---

Kubernetes 让基础设施变得更可编程、更易扩展、更有韧性。它同时也让生产系统更难推理。负载会迁移，副本会翻新，依赖会增殖，而一个用户请求在完成之前，可能穿过 ingress、Service、队列、存储和后台 worker。

正是这种复杂度，让"只看仪表盘"不再够用。指标可以显示出了问题，但它们很少解释问题为什么发生、故障从哪里开始、影响半径有多大。在 Kubernetes 中，可观测性始于 telemetry，但只有当这些 telemetry 帮助运维者从症状走向理解时，它才真正有用。

## 监控展示症状

传统监控是为回答预设问题而建的。CPU 是否超过阈值？内存是否在上涨？错误率是否在升高？这些问题都是必要的，但它们假设团队已经知道自己该找什么。

Kubernetes 挑战的正是这个假设。现代事故往往源自组件之间的交互，而不是某一台明显坏掉的机器。一次发布（rollout）可能在 Deployment 层面看起来健康，却通过下游依赖、吵闹的重试循环或过载的控制面路径制造延迟。

监控依然重要，但它不是全部。它告诉团队"你们有麻烦了"。可观测性帮助团队调查那些事先没有预料到的问题。

## 可观测性产生理解

在 CNCF 的视角里，可观测性涵盖面向云原生工作负载的 instrumentation、采集、处理、存储、查询、整理与关联，对象包括指标、日志、trace 和 profiling 数据。这个范围很重要，因为可观测性不是某一个工具或某一块仪表盘，它是系统的一种设计属性，也是团队的一种运营模型。

一个有用的思考方式是：当系统暴露出足够多高质量的信号，让工程师能从业已可见的输出推断内部行为时，这个系统就是可观测的。落到实践上，这意味着事故响应变成一次有引导的调查，而不是一场猜测。

对 Kubernetes 团队而言，这个转变是深刻的。他们不必在互不相关的图表和终端命令之间反复跳转，而是可以沿着证据，在基础设施状态、负载行为与请求流之间穿行。这就是"看着一个集群"和"理解一个集群"的区别。

## 指标是入口

指标通常是团队采用的第一个信号，因为它们高效、是数值型的，天然适合告警与趋势分析。与更详细的信号相比，指标把复杂行为压缩成时间序列，采集、存储和查询都相对便宜。

在 Kubernetes 中，指标回答第一批运维问题：节点是否承压？Pod 是否在重启？请求延迟是否在攀升？API server 是否在变慢？工作队列是否在堆积？这些信号会最先浮出麻烦的苗头。

指标在两种运维常用模式上尤其有力：

- 面向服务的 RED：rate、errors、duration。
- 面向基础设施的 USE：utilization、saturation、errors。

这些模式之所以有效，是因为它们把 telemetry 对齐到事故中真正要紧的问题。请求率上升而延迟稳定，讲的是一个故事；流量平稳而延迟与饱和度同时上升，讲的是另一个故事。指标给团队的是现场的第一张草图。

### 示例：服务指标

一个简单的应用就可以暴露请求计数和延迟直方图，同时支撑 SLO 与事故分诊。

```python
from prometheus_client import Counter, Histogram, start_http_server
from flask import Flask, request
import time

app = Flask(__name__)

REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status_code"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "route", "status_code"],
    buckets=[0.05, 0.1, 0.25, 0.5, 1, 2, 5],
)

@app.route("/checkout", methods=["POST"])
def checkout():
    start = time.time()
    status_code = 200
    try:
        time.sleep(0.12)
        return {"status": "ok"}, status_code
    except Exception:
        status_code = 500
        raise
    finally:
        duration = time.time() - start
        REQUESTS_TOTAL.labels(request.method, request.path, str(status_code)).inc()
        REQUEST_DURATION.labels(request.method, request.path, str(status_code)).observe(duration)

if __name__ == "__main__":
    start_http_server(8000)
    app.run(host="0.0.0.0", port=8080)
```

这类 instrumentation 的价值在于，Counter 和 Histogram 非常适合持续观察流量、错误率与延迟。Histogram 尤其重要，因为它支持基于分位数的分析，而这往往比平均值更接近用户实际体验。

## 只有指标并不构成理解

指标非常擅长告诉团队"行为变了"，但在保留单个事件的上下文方面较弱。延迟尖峰可能已经出现在图表上，而背后的原因藏在一个特定的调用路径、一个依赖或一类不寻常的请求里。

这个局限在 Kubernetes 中更明显，因为标签会诱使团队把每一个细节都塞进指标。这通常导致 cardinality 问题：过多的唯一标签组合会推高成本、降低查询性能。

CNCF 可观测性白皮书在这一点上很直接：指标之所以高效，是因为它的维度保持相对稳定；当被用来表示高度唯一的事件时，它就不再高效。试图把 request ID、user ID 或其他近唯一值编码进指标，通常正是"这个细节应该由别的信号承载"的信号。

### 示例：基于服务质量而非资源的告警

告警应当反映服务风险，而不只是资源不适。延迟目标通常比一个通用的 CPU 阈值更有意义，因为它把 telemetry 连到了用户影响上。

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: checkout-alerts
  namespace: observability
spec:
  groups:
  - name: checkout-slo
    rules:
    - alert: CheckoutHighLatency
      expr: |
        histogram_quantile(
          0.99,
          sum by (le) (
            rate(http_request_duration_seconds_bucket{route="/checkout"}[10m])
          )
        ) > 1
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Checkout p99 latency is above 1s"
        description: "The checkout path is exceeding its latency objective for 10 minutes."
```

有意义的告警是 CNCF 可观测性指南的核心关切之一：它强调阈值、规则、仪表盘与策略的最佳实践，而不是无差别的告警数量。

## 日志解释局部上下文

日志提供了指标所缺乏的叙事。它们逐条保留事件细节，因此适合用来理解某个服务、组件或进程在特定时刻正在做什么。

在 Kubernetes 中，日志的结构化程度越高，威力越大。一致的字段——timestamp、severity、服务名、namespace、Pod 身份、请求路径、trace context——让日志可以跨负载搜索与关联。

很多团队正是从这里迈出从"收集数据"到"真正的可观测性"的第一步。指标指向受影响的服务，而一行日志揭示了导致它的超时、异常、配置问题或依赖故障。

### 示例：结构化应用日志

```python
import json
import logging
import sys
from datetime import datetime, timezone

logger = logging.getLogger("checkout")
handler = logging.StreamHandler(sys.stdout)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

def log_event(level, message, **fields):
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "service.name": "checkout",
        "k8s.namespace.name": "production",
        "message": message,
        **fields,
    }
    logger.info(json.dumps(payload))

log_event(
    "error",
    "payment authorization failed",
    route="/checkout",
    http_status_code=502,
    trace_id="4f8b9c1d3a2e7f10",
    error_type="upstream_timeout",
)
```

这个模式的价值在于一致性。在多种信号之间复用同一套元数据结构，可以改善关联，并降低事故响应时的摩擦。

## Trace 揭示请求路径

分布式 trace 回答的是与指标、日志不同的问题。它展示单个请求如何在系统中流动，以及时间花在了沿途的哪一段。

这在 Kubernetes 中尤其重要，因为生产故障往往是分布式故障。用户看到的是一个慢请求或一次失败请求，但底层问题可能涉及多个服务、重试、队列边界或数据库调用。

让这一切成立的是 trace context 传播。[CNCF 白皮书](https://github.com/cncf/tag-observability/blob/main/whitepaper.md) 把标准化传播列为跨服务保留关系的机制，使来自不同参与方的 span 可以挂到同一个请求上下文下。

> 💡 **译注**：为什么"标准化传播"是不可替代的？trace 的父子关系不靠后端拼装，而是靠每一次跨进程调用时把 `traceparent`（W3C Trace Context）等上下文头透传下去。只要链路上任何一跳的中间件、消息队列或自研 RPC 丢掉了这个头，span 就会断开成两棵树——后端再怎么关联也补不回来。所以 context propagation 是"必须每个组件都做对"的事，而语义约定的统一头格式正是为了让它可被所有厂商实现。

### 示例：Python tracing instrumentation

```python
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

resource = Resource.create({
    "service.name": "checkout",
    "service.namespace": "storefront",
    "deployment.environment": "prod",
})

provider = TracerProvider(resource=resource)
provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

def process_checkout(order_id, cart_total):
    with tracer.start_as_current_span("checkout.request") as span:
        span.set_attribute("order.id", order_id)
        span.set_attribute("cart.total", cart_total)
        reserve_inventory(order_id)
        authorize_payment(order_id)
        return {"status": "ok"}

def reserve_inventory(order_id):
    with tracer.start_as_current_span("inventory.reserve"):
        pass

def authorize_payment(order_id):
    with tracer.start_as_current_span("payment.authorize"):
        pass
```

通用的 semantic conventions 能进一步改善这一点，因为它们为 trace、metric、log 和 resource 标准化了名称与属性，让 telemetry 更容易跨代码库和平台关联与消费。

## 关联之处，意义浮现

Kubernetes 可观测性中最重要的转变不是采集更多数据，而是把信号连接起来，让团队可以从一个问题自然地走到下一个问题。

一次实际的调查通常沿着这条路径展开：

1. 指标发现延迟回退或 SLO 违例。
2. trace 显示是哪一跳服务、哪个下游依赖消耗了时间。
3. 一行日志揭示确切的局部失败、重试模式或异常。

这条流程正是"关联式可观测性"能降低平均理解时间的原因。团队不再被迫用直觉作胶水，在三个互不相干的系统里检索，上下文跟着调查一起走。

CNCF 白皮书建议尽可能在多种信号之间使用同一套元数据结构，并强烈建议在 tracing 与 logging 之间共享请求标识符，以支持底层关联。这条建议是实践性的，不是理论性的：如果日志和 trace 使用同一个请求身份，工程师可以在两者之间直接跳转，而不必手工重建那次事件。

{{< figure src="/images/posts/cncf/1589-observability-in-kubernetes-from-metrics-to-meaning/02-correlation-path.svg"
    caption="一次真实排障的关联路径：指标先报出 p99 越过 1s，trace 用 trace_id 指出 payment.authorize 这一跳最耗时，日志再用同一个 request context 给出 upstream_timeout 的确切原因。" >}}

## Semantic conventions 让 telemetry 可复用

当每个团队都自创字段名、span 名、单位和标签时，telemetry 就变得难用。一个服务写 `svc`，另一个写 `service`，第三个写 `app_name`。查询变脆，仪表盘变吵，事故分析变慢。

Semantic conventions 通过为多种信号类型（包括 traces、metrics、logs、profiles 和 resources）定义属性上的通用名称、类型、含义与合法取值来解决这个问题。它们的目的不是装饰。标准化的 telemetry 能提升跨系统的关联性、可移植性与可理解性。

在 Kubernetes 环境中，resource 元数据尤其有价值。围绕服务身份、namespace、工作负载和环境的稳定属性，让事故期间在 telemetry 之间转轴更容易，即使 Pod 生命周期很短、调度变化很快。

### 示例：Collector pipeline

Collector 这一层之所以有用，是因为它把 instrumentation 与导出策略解耦。它让团队可以一致地对 telemetry 做富化、批处理和路由。

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: otel-collector-config
  namespace: observability
  labels:
    app: otel-collector

data:
  collector.yaml: |
    receivers:
      otlp:
        protocols:
          grpc:
          http:

    processors:
      batch: {}
      resource:
        attributes:
          - key: k8s.cluster.name
            value: production-cluster
            action: upsert

    exporters:
      debug: {}

    service:
      pipelines:
        traces:
          receivers: [otlp]
          processors: [resource, batch]
          exporters: [debug]
        metrics:
          receivers: [otlp]
          processors: [resource, batch]
          exporters: [debug]
        logs:
          receivers: [otlp]
          processors: [resource, batch]
          exporters: [debug]
```

这个模式反映了 CNCF 更宏观的目标：在可观测性方案之间实现互操作，而不强制某一条实现路径。

## Profiling 也属于这个故事

指标、日志、trace 这个熟悉的"三件套"通常足够起步，但它不是可观测性的终点。CNCF 白皮书把 profiling 视为另一种有价值的信号，因为它能在细粒度上解释代码为什么在消耗 CPU、内存或其他资源。

当团队已经知道哪个服务慢、哪条请求路径受影响时，这个补充就很关键。profile 可以指出是哪个函数或哪段代码路径，造成了产生症状的那部分资源行为。

对 Kubernetes 运维者来说，这意味着"从指标到理解"实际上是一段成熟度旅程：指标指出症状，trace 框定路径，日志解释事件，profile 定位代码级原因。

{{< figure src="/images/posts/cncf/1589-observability-in-kubernetes-from-metrics-to-meaning/01-signal-ladder.svg"
    caption="四种信号各自回答一个问题：指标圈定哪个服务、trace 指出哪一跳、日志给出哪一次事件、profile 归因到哪段代码。越往右采集越贵，所以应当由左向右逐级下钻，而不是一开始就全量采集。" >}}

## 为信号质量而设计

采集更多 telemetry 并不保证更好的可观测性。当 telemetry 是有意为之、稳定、并且绑在工程师真正要做的决策上时，系统才变得更好观测。

一个成熟的 Kubernetes 可观测性设计通常包含这些实践：

- 如果团队手上已经有指标和日志，就从它们开始，然后有意识地扩展。
- 在指标中优先使用服务级和工作负载级维度，而不是高度唯一的标签。
- 在指标、日志和 trace 之间使用一致的元数据。
- 给日志附上请求或 trace 标识符，让 trace↔log 的转轴变得容易。
- 基于服务质量和可靠性风险告警，而不只是原始的基础设施不适。
- 把可观测性当作应用与平台设计的一部分，而不是部署后的附加项。

这些选择既改善技术系统，也改善运维它的人的感受。证据越容易穿行，团队在压力下推理故障就越快。

## 一个实际的排障例子

设想 Kubernetes 里一个 checkout 服务在发布之后开始违反延迟目标。仪表盘显示 p99 延迟上升，但 CPU 和内存正常。此时，指标已经定位了症状，但没有定位原因。

对某个慢请求做一次 trace，发现大部分延迟在 payment authorization 那个 span 里。这把问题从"checkout 路径变慢"缩小到"某个特定下游依赖变慢"。

这条 trace 对应的日志显示，同一个请求上下文下反复出现 upstream timeout 消息。此刻团队不仅知道变了什么，也知道该采取什么动作：回滚那个依赖侧的改动、抑制重试放大，或者在调查期间切走流量。

这个序列就是可观测性的本质。集群不再是一堆图表的集合，它变成了一个可解释的系统。

## 从数据到决策

可观测性真正的目的不是积累 telemetry，而是支撑决策。好的 telemetry 帮助团队判断该扩缩、回滚、故障转移、修改告警、改进 SLO，还是重写一段低效的路径。

在 Kubernetes 这种抽象层快速增殖的环境里，正是这种决策支撑把运维从被动猜测变成有纪律的工程。指标依然重要，但它的角色是打开调查，而不是结束调查。

从指标走向理解，发生在 telemetry 被关联起来、带上上下文、并且是针对真实运维问题而设计的时候。到那时，可观测性就不再是一个仪表盘项目，而是可靠云原生系统被构建和运行的方式本身。

---

## 总结

- **先分清两种问题。** 阈值告警适合已知故障模式；Kubernetes 里真正难的事故来自组件交互，需要靠关联去调查，而不是靠再加一块图表。
- **指标负责开场，不负责收尾。** RED/USE 能把范围从"整个集群"收窄到"某个服务 / 某个节点压力维度"，但延迟尖峰的具体成因必须交给 trace 和日志。
- **cardinality 是设计选择的后果。** 把 request ID、user ID 放进标签不是"更细的观测"，而是把指标当数据库用；这类细节应该交给日志或 span 属性。
- **关联的抓手是统一的元数据。** 同一套 `service.name` / `k8s.namespace.name` / `trace_id` 跨三种信号复用，才能实现 trace↔log 的即时跳转。
- **成本是阶梯状的。** 指标最便宜、profile 最贵，正确做法是由左向右逐级下钻，只对已经缩小范围的怀疑对象开高成本信号。
- 一句话：可观测性的产出不是更多数据，而是团队在压力下更快做出正确决定的证据链。
