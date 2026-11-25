# Skyscanner：跨 24 个生产集群管理 OpenTelemetry Collector

> 原文: https://opentelemetry.io/docs/guidance/reference-implementations/skyscanner/

> 作者: Johanna Öjeling (Grafana Labs), Juliano Costa (Datadog), Tristan Sloughter (社区), Neil Fordyce (Skyscanner) | 2026年4月21日

本参考实现描述了 [Skyscanner](https://www.skyscanner.net/)——总部位于苏格兰爱丁堡的全球旅行搜索平台——如何大规模运行 OpenTelemetry。拥有 1400 名全球员工、跨 24 个生产 Kubernetes 集群运行超过 1000 个微服务，Skyscanner 的 OpenTelemetry 之旅为大规模运营的组织提供了宝贵经验。

---

## 目录

- [组织结构](#组织结构)
- [OpenTelemetry 采用](#opentelemetry-采用)
- [架构：集中路由，分布式收集](#架构集中路由分布式收集)
- [配置：从简单开始，逐步演进](#配置从简单开始逐步演进)
- [插桩策略](#插桩策略)
- [部署和发布管理](#部署和发布管理)
- [经验总结](#经验总结)

---

## 组织结构

Hubble 团队由 6 名平台工程师组成，管理 Skyscanner 的大部分 Collector。作为更广泛的平台工程组织的一部分，他们负责运行 Skyscanner 主要基于 Java 的微服务架构的计算平台。

服务团队本身从部署和遥测收集基础设施中抽象出来。对于 Java 服务，团队继承包含预配置 OpenTelemetry Java 代理的基础 Docker 镜像。对于 Python 和 Node.js 服务，平台团队提供根据环境和资源属性设置合理默认值的包装库。

```
Skyscanner 可观测性组织结构：

┌─────────────────────────────────────────────────────┐
│                    Skyscanner                        │
│                  1400 员工                           │
│                1000+ 微服务                          │
│                24 生产集群                           │
├─────────────────────────────────────────────────────┤
│                                                      │
│  ┌──────────────────────────────────────────────┐   │
│  │  Hubble 平台团队 (6人)                       │   │
│  │  - 管理 Collector 基础设施                   │   │
│  │  - 提供基础 Docker 镜像                      │   │
│  │  - 提供包装库 (Python/Node.js)               │   │
│  └──────────────────────────────────────────────┘   │
│                     │                                │
│      ┌──────────────┼──────────────┐               │
│      │              │              │                  │
│      ▼              ▼              ▼                  │
│  ┌────────┐    ┌────────┐    ┌────────┐             │
│  │Java    │    │Python  │    │Node.js │             │
│  │服务团队│    │服务团队│    │服务团队│             │
│  │        │    │        │    │        │             │
│  │继承基础│    │使用包装│    │使用包装│             │
│  │镜像    │    │库      │    │库      │             │
│  └────────┘    └────────┘    └────────┘             │
│                                                      │
│  服务团队从部署和遥测收集中抽象出来                  │
│  无需深入 OpenTelemetry 知识即可获得开箱即用可观测性 │
└─────────────────────────────────────────────────────┘
```

---

## OpenTelemetry 采用

Skyscanner 的 OpenTelemetry 之旅始于 2021 年。公司正从内部构建的开源技术栈迁移到商业供应商，但希望避免供应商锁定。

> "我们希望以供应商无关的方式迁移到供应商。" — [Neil Fordyce](https://github.com/neilfordyce)，Skyscanner Hubble 平台团队软件工程师

这种供应商无关的方法使他们采用 OpenTelemetry Collector 作为遥测基础设施的核心组件。

---

## 架构：集中路由，分布式收集

Skyscanner 的 Collector 架构具有中央 DNS 端点和基于 Istio 的智能路由。无论服务在全球何处运行或在哪个集群中，它们都将遥测发送到此单一地址。Istio 处理将请求路由到最近可用 Collector 的工作。

```
Skyscanner 整体架构：

┌─────────────────────────────────────────────────────────────┐
│                     全局单一 DNS 端点                        │
│                  otel.skyscanner.net                         │
└──────────────────────────┬──────────────────────────────────┘
                           │
                    ┌──────┴──────┐
                    │  Istio 路由  │
                    │  (智能路由到 │
                    │  最近 Collector)│
                    └──────┬──────┘
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
   │  集群 1-8   │  │  集群 9-16  │  │ 集群 17-24  │
   │  (Dev+Alpha)│  │  (Beta)     │  │ (Production)│
   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
          │                │                │
          ▼                ▼                ▼
   ┌─────────────────────────────────────────────┐
   │              每集群内                         │
   │  ┌─────────────────┐  ┌─────────────────┐   │
   │  │ Gateway         │  │ Agent           │   │
   │  │ Collector       │  │ Collector       │   │
   │  │ (Replica Set)   │  │ (DaemonSet)     │   │
   │  │                 │  │                 │   │
   │  │ - OTLP 追踪/指标│  │ - Prometheus    │   │
   │  │ - Zipkin (Istio)│  │   抓取          │   │
   │  │ - spanmetrics   │  │ - 基础设施指标  │   │
   │  └────────┬────────┘  └────────┬────────┘   │
   └───────────┼────────────────────┼────────────┘
               │                    │
               └────────┬───────────┘
                        │
                        ▼
               ┌────────────────┐
               │  可观测性供应商  │
               │  (OTLP)         │
               └────────────────┘
```

### 两种 Collector 模式

部署由两种不同的 Collector 模式组成：

| Collector | 部署方式 | 职责 |
|-----------|---------|------|
| **Gateway Collector** | Replica Set | 处理来自大多数服务的批量 OTLP 流量（追踪和指标），大部分处理在此发生 |
| **Agent Collector** | DaemonSet | 从尚不支持原生 OTLP 的开源和平台服务抓取 Prometheus 端点 |

```
Gateway Collector 详细架构：

┌─ Gateway Collector ──────────────────────────────────────┐
│                                                          │
│  接收:                                                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ OTLP     │  │ OTLP     │  │ Zipkin    │              │
│  │ Metrics  │  │ Traces   │  │ (Istio)   │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │              │              │                    │
│       ▼              ▼              ▼                    │
│  ┌──────────────────────────────────────────┐          │
│  │           处理管道                        │          │
│  │  - spanmetrics connector (Istio→指标)    │          │
│  │  - transform (Istio属性→语义约定)         │          │
│  │  - filter (404 错误过滤)                  │          │
│  │  - memory_limiter                        │          │
│  │  - batch                                 │          │
│  └──────────────────┬───────────────────────┘          │
│                     │                                    │
│                     ▼                                    │
│              ┌──────────┐                                │
│              │ OTLP     │                                │
│              │ 导出器   │                                │
│              └──────────┘                                │
└──────────────────────────────────────────────────────────┘

Agent Collector 详细架构：

┌─ Agent Collector (DaemonSet) ───────────────────────────┐
│                                                          │
│  每节点运行，抓取本地 Prometheus 端点:                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ node     │  │ kube-    │  │ kubelet   │              │
│  │ exporter │  │ state-   │  │ metrics   │              │
│  │          │  │ metrics  │  │           │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       └──────────────┼──────────────┘                    │
│                      │                                   │
│                      ▼                                   │
│  ┌──────────────────────────────────────────┐          │
│  │  最小处理:                                │          │
│  │  - memory_limiter                        │          │
│  │  - batch                                  │          │
│  │  - 属性清理                                │          │
│  └──────────────────┬───────────────────────┘          │
│                     │                                    │
│                     ▼                                    │
│              ┌──────────┐                                │
│              │ OTLP     │                                │
│              │ 导出器   │                                │
│              └──────────┘                                │
└──────────────────────────────────────────────────────────┘
```

---

## 配置：从简单开始，逐步演进

当 Skyscanner 在 2021 年首次部署 Collector 时，配置极简：memory limiter、batch 处理器和用于追踪的 OTLP 导出器。

```
配置演进时间线：

2021 (初始)
┌──────────────────────────────────┐
│ memory_limiter                    │
│ batch                             │
│ otlp exporter (traces)            │
└──────────────────────────────────┘
         │
         ▼ 随时间有机演进
┌──────────────────────────────────┐
│ + metrics 管道                    │
│ + Istio span 摄入                 │
│ + span-to-metrics 转换            │
│ + filter 处理器 (减少噪声/成本)   │
│ + 404 过滤逻辑                    │
└──────────────────────────────────┘
```

### 将 Istio Service Mesh Span 转为平台指标

Skyscanner 对 Collector 最具创新的使用之一是从 Istio service mesh span 生成指标。

Istio 的原生指标存在基数爆炸问题，会压垮其 Prometheus 部署。此外，Skyscanner 运营许多现成服务，他们不拥有代码但仍需要一致的指标。

```
解决方案：从 Istio span 生成平台指标

┌─────────────────────────────────────────────────────┐
│  Istio Service Mesh                                 │
│  ┌──────────────────────────────────────────┐      │
│  │  原生指标: 基数爆炸 ❌                    │      │
│  │  → 压垮 Prometheus                        │      │
│  └──────────────────────────────────────────┘      │
│                                                      │
│  替代方案:                                           │
│  ┌──────────────────────────────────────────┐      │
│  │  Istio 发出 spans (Zipkin/OTLP)          │      │
│  │           │                               │      │
│  │           ▼                               │      │
│  │  ┌─────────────────────────────────┐     │      │
│  │  │ Collector                       │     │      │
│  │  │  - Zipkin receiver 接收          │     │      │
│  │  │  - transform 转换为语义约定      │     │      │
│  │  │  - spanmetrics connector         │     │      │
│  │  │    生成一致指标                  │     │      │
│  │  └─────────────────────────────────┘     │      │
│  │           │                               │      │
│  │           ▼                               │      │
│  │  一致的平台级 HTTP 指标 ✅               │      │
│  │  - 无需应用插桩                          │      │
│  │  - 遵循语义约定                          │      │
│  │  - 低于原生 Istio 指标的基数             │      │
│  └──────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────┘
```

> "我们可以在平台级别做到这一点，而无需应用所有者插桩他们的代码。" — Neil

spanmetrics connector 配置从 span 中提取关键维度：

```yaml
connectors:
  spanmetrics:
    aggregation_temporality: AGGREGATION_TEMPORALITY_DELTA
    dimensions:
      - name: http.status_code
      - name: grpc.status_code
      - name: rpc.service
      - name: rpc.method
      - name: prot
      - name: flag
      - name: k8s.deployment.name
      - name: k8s.replicaset.name
      - name: destination_subset
    dimensions_cache_size: 15000000
    histogram:
      exponential:
        max_size: 160
      unit: ms
    metrics_flush_interval: 30s
```

Collector 然后转换这些指标使用语义约定名称如 `http.client.duration` 和 `http.server.duration`，按集群、服务名和 HTTP 状态码聚合。这为每个服务提供平台级 HTTP 指标，无需代码更改，一致命名遵循语义约定，且基数低于原生 Istio 指标。

### 404 错误挑战

Collector 配置中一个值得注意的挑战涉及缓存服务返回 HTTP 404 表示缓存中不存在条目。Collector 将这些 404 视为错误，触发 100% 追踪采样——而这实际上是正常的高频行为。

```
404 错误挑战：

┌─────────────────────────────────────────────────────┐
│  缓存服务行为                                        │
│  ┌──────────────────────────────────────────┐      │
│  │  缓存未命中 → HTTP 404 (正常行为)        │      │
│  │  高频发生                                  │      │
│  └──────────────────────────────────────────┘      │
│           │                                          │
│           ▼                                          │
│  ┌──────────────────────────────────────────┐      │
│  │  Collector 将 404 视为错误                │      │
│  │  → 触发 100% 追踪采样                    │      │
│  │  → 大量"错误"追踪 ❌                      │      │
│  └──────────────────────────────────────────┘      │
│           │                                          │
│           ▼ 解决方案                                  │
│  ┌──────────────────────────────────────────┐      │
│  │  filter 处理器:                           │      │
│  │  匹配特定缓存服务的 404 span              │      │
│  │  unset 错误状态                            │      │
│  │  → 阻止触发错误采样 ✅                    │      │
│  └──────────────────────────────────────────┘      │
└─────────────────────────────────────────────────────┘
```

解决方案是添加 filter 处理器为这些特定 404 响应 unset 错误状态：

```yaml
processors:
  span/unset_cache_client_404:
    include:
      attributes:
        - key: http.response.status_code
          value: ^404$
        - key: server.address
          value: ^(service-x\.skyscanner\.net|service-y\.skyscanner\.net|service-z\.skyscanner\.net|service-z-\w{2}-\w+-\d\.int\.\w{2}-\w+-\d\.skyscanner\.com)$
      match_type: regexp
    regexp:
      cacheenabled: true
      cachemaxnumentries: 1000
    status:
      code: Unset
```

> "如果我们从一开始就有那个 filter 处理器，我们会有更高质量、更易使用的追踪。" — Neil

然而，Neil 指出，随着 OpenTelemetry SDK [声明式配置](/docs/languages/sdk-configuration/declarative-configuration/) 的引入，此类过滤现在可以由服务团队自己以分散方式配置，而无需更改中央 Collector 配置。

---

## 插桩策略

Skyscanner 以 Java 为主的环境显著受益于 OpenTelemetry 的自动插桩能力。Java 代理预配置在基础 Docker 镜像中，开箱即用提供 HTTP 和 gRPC span 生成。

### 有主见的自动插桩

团队采取刻意有主见的自动插桩方法。不是默认启用一切，而是从相反方向开始：所有插桩在共享基础 Docker 镜像中**禁用**，只显式启用精选集合。

```
插桩策略：默认禁用，按需启用

┌─────────────────────────────────────────────────────┐
│  传统方式                     Skyscanner 方式       │
│  ┌──────────────────┐        ┌──────────────────┐  │
│  │ 默认启用所有     │        │ 默认禁用所有     │  │
│  │ 按需禁用         │  vs    │ 按需启用         │  │
│  └──────────────────┘        └──────────────────┘  │
│  ❌ 噪声多                   ✅ 一致性高          │
│  ❌ 难以控制                  ✅ 噪声少            │
│                               ✅ 精选启用          │
└─────────────────────────────────────────────────────┘

默认启用的插桩:
┌─────────────────────────────────────────────────────┐
│ - 运行时遥测 (runtime-telemetry)                    │
│ - 异步 HTTP 客户端 (async-http-client)             │
│ - Apache HTTPClient                                │
│ - JAX-RS                                           │
│ - gRPC                                             │
│ - Jetty                                            │
│ - 常见 HTTP 客户端                                 │
│ - 执行器插桩 (executor)                            │
│ - 日志上下文传播                                   │
└─────────────────────────────────────────────────────┘
```

> "这有点是反过来的。我们禁用一切，然后启用我们需要的。" — Neil

### 设置 Java 代理

```dockerfile
# 用作 OpenTelemetry Java 代理来源的镜像
FROM ghcr.io/open-telemetry/opentelemetry-operator/autoinstrumentation-java:2.25.0 AS otel

# 定义所有 Java 微服务继承的通用基础镜像
FROM image/registry/public-java-image:x.y.z

# 从 OTel 镜像复制 OpenTelemetry Java 代理
COPY --from=otel /javaagent.jar $OPEN_TELEMETRY_DIRECTORY/opentelemetry-javaagent.jar
ENV OTEL_AGENT=$OPEN_TELEMETRY_DIRECTORY/opentelemetry-javaagent.jar

# 为组织中的每个人选择合理的默认值
ENV OTEL_METRICS_EXPORTER="otlp"
ENV OTEL_TRACES_EXPORTER="otlp"
ENV OTEL_LOGS_EXPORTER="none"
ENV OTEL_EXPORTER_OTLP_METRICS_TEMPORALITY_PREFERENCE="DELTA"
ENV OTEL_EXPERIMENTAL_METRICS_VIEW_CONFIG="otel-view.yaml"
ENV OTEL_EXPORTER_OTLP_ENDPOINT="http://otel.skyscanner.net"
ENV OTEL_INSTRUMENTATION_COMMON_DEFAULT_ENABLED="false"
ENV OTEL_INSTRUMENTATION_RUNTIME_TELEMETRY_ENABLED="true"
ENV OTEL_INSTRUMENTATION_ASYNC_HTTP_CLIENT_ENABLED="true"
ENV OTEL_INSTRUMENTATION_APACHE_HTTPCLIENT_ENABLED="true"

COPY run.sh /usr/bin/run.sh
```

启动脚本 `run.sh` 从部署提供的环境变量构造 `-javaagent` 标志和 `otel.resource.attributes`：

```bash
# 设置 OTel 资源属性
# 这些变量由我们的部署系统自动设置
setup_otel_agent() {
    if [[ -n "$AWS_REGION" ]]; then CLOUD_REGION="cloud.region=${AWS_REGION},"; else CLOUD_REGION=""; fi
    if [[ -n "$AWS_ACCOUNT" ]]; then CLOUD_ACCOUNT_ID="cloud.account.id=${AWS_ACCOUNT},"; else CLOUD_ACCOUNT_ID=""; fi
    if [[ -n "$CLUSTER_NAME" ]]; then K8S_CLUSTER_NAME="k8s.cluster.name=${CLUSTER_NAME},"; else K8S_CLUSTER_NAME=""; fi
    if [[ -n "$SERVICE" ]]; then SERVICE_NAME="service.name=${SERVICE}"; else SERVICE_NAME=""; fi
    echo -n "-javaagent:$OTEL_AGENT" \
        "-Dotel.resource.attributes=${CLOUD_REGION}${CLOUD_ACCOUNT_ID}${K8S_CLUSTER_NAME}${SERVICE_NAME}"
}

JAVA_OPTS="-D64 -server -showversion $(setup_otel_agent) ${ADDITIONAL_JAVA_OPTS:-}"

exec java $JAVA_OPTS "$@"
```

单个服务 Dockerfile 继承相同基础并仅添加该服务需要的额外插桩：

```dockerfile
FROM image/registry/skyscanner-java-base:x.y.z

COPY my-service.jar

# 如果 my-service 需要启用其他非默认插桩，很容易扩展
ENV OTEL_INSTRUMENTATION_OPENAI_ENABLED=true
ENV OTEL_INSTRUMENTATION_OKHTTP_ENABLED=true

CMD exec /usr/bin/run.sh -jar my-service.jar server
```

### Span 要，指标不要（默认）

Skyscanner 策略中一个特别有趣的方面是他们如何处理指标与追踪。虽然 HTTP 和 gRPC 插桩已启用，但团队**刻意丢弃**大多数 SDK 生成的 HTTP 和 RPC 指标。这是因为他们已经从 Istio service mesh span 派生了一致、低基数的平台指标。

```
指标 vs 追踪策略：

┌─────────────────────────────────────────────────────┐
│  SDK 生成的遥测                                     │
│  ┌──────────────┐    ┌──────────────┐              │
│  │ HTTP 指标    │    │ HTTP Spans   │              │
│  │ ❌ 丢弃      │    │ ✅ 保留      │              │
│  │ (已有 Istio  │    │ (保留分布式  │              │
│  │  派生指标)   │    │  追踪)       │              │
│  └──────────────┘    └──────────────┘              │
│  ┌──────────────┐    ┌──────────────┐              │
│  │ RPC 指标     │    │ RPC Spans    │              │
│  │ ❌ 丢弃      │    │ ✅ 保留      │              │
│  └──────────────┘    └──────────────┘              │
│                                                      │
│  实现: OpenTelemetry SDK Views                     │
│  ┌──────────────────────────────────────────┐      │
│  │  - selector: http.*                       │      │
│  │    view: aggregation: drop               │      │
│  │  - selector: rpc.*                        │      │
│  │    view: aggregation: drop               │      │
│  └──────────────────────────────────────────┘      │
│                                                      │
│  服务团队可选择性重新启用特定指标                   │
│  (如需要 Istio 提供之外的额外粒度)                   │
│  重新启用时通常重命名以避免与 Istio 指标冲突         │
└─────────────────────────────────────────────────────┘
```

他们使用 OpenTelemetry SDK views 丢弃指标聚合同时保留追踪：

```yaml
# 默认 Skyscanner 指标视图配置
# 丢弃 http 和 rpc 指标，因为已有 Istio 指标
# 仍希望追踪工作，所以不禁用插桩
- selector:
    instrument_name: http.*
  view:
    aggregation: drop
- selector:
    instrument_name: rpc.*
  view:
    aggregation: drop
```

当团队确实重新启用 SDK 指标时，他们通常重命名以避免与现有 Istio 派生指标冲突或重复计数：

```yaml
# 扩展视图列表以保留特定指标
# 例如保留 http.server.request.duration，但继续丢弃 http.client.*
- selector:
    instrument_name: http.server.request.duration
  view:
    # 重命名，因为已有名为 http.server.request.duration 的 Istio 指标
    # 避免冲突和重复计数
    name: app.http.server.request.duration
    attribute_keys:
      - http.request.method
      - http.route
      - http.response.status_code
```

---

## 部署和发布管理

Skyscanner 使用 OpenTelemetry Collector Contrib 发行版，因为它包含所需的一切。团队了解到 Contrib 不推荐用于生产，计划探索构建仅包含所需组件的自定义 Collector 镜像。

### 升级节奏

| 项目 | 频率 | 备注 |
|------|------|------|
| Collector 升级 | 约每 6 个月 | 如跟踪特定功能或关键修复则更频繁 |
| 信息源 | RSS 订阅 + CNCF Slack | 保持对发布的了解 |

### 渐进式发布策略

```
Skyscanner Collector 发布流程：

┌────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  Dev   │──► │ Alpha 生产   │──► │ Beta 生产    │──► │ 剩余生产     │
│ 集群   │    │ (3个集群)    │    │ (8个集群)    │    │ (13个集群)   │
└────────┘    └──────────────┘    └──────────────┘    └──────────────┘
   │                 │                  │                   │
   │  测试和          │  进一步          │  更广泛           │  全部
   │  验证            │  验证            │  验证             │  部署
   │                 │                  │                   │
   ▼                 ▼                  ▼                   ▼
 发现问题 → 修复 → 重新发布 (在 Dev/Alpha 阶段)

使用 Argo CD 部署，通过层级间的 Pull Request 提升变更

> "我们肯定在开发测试集群中搞砸过东西，然后在进一步推广之前修复了它们。" — Neil
```

这种渐进方法在配置问题到达生产之前就捕获了它们。虽然他们还没有 Collector 部署的自动化测试和回滚能力，但这些改进已在计划中。

---

## 经验总结

### 运行良好的方面

> "它确实相当无痛。" — Neil

| 方面 | 评价 |
|------|------|
| **灵活性** | Collector 最大的优势。"我们设定要做的每件事，我们都能够实际交付。我认为这说明了它有多灵活。" |
| **OTLP 协议** | 通过简单配置提供供应商独立性 |
| **发布说明** | 清晰、组织良好 |
| **社区响应** | 团队成员发现 Collector 组件内存泄漏并贡献修复时，社区响应迅速 |

### 教训和痛点

| 痛点 | 详情 |
|------|------|
| **旧版语义约定** | 仍使用旧版不稳定 HTTP 语义约定。升级需要更新多个 transform 处理器规则，手动交叉引用文档 |
| **Weaver 未集成** | 了解 [Weaver](https://github.com/open-telemetry/weaver) 用于语义约定管理，但尚未集成到工作流中 |
| **6个月升级间隔** | 一次遇到多个破坏性变更。虽然发布说明清晰，但一次审查6个月更新比保持更新节奏更费力 |

### 给他人的建议

| 建议 | 说明 |
|------|------|
| **从简单开始** | 仅用 memory limiter、batch 处理器和基础导出器开始。按需增加复杂性 |
| **第一天就设 memory limiter** | 立即设置以防止扩展时的内存问题 |
| **尽早考虑 filter 处理器** | 理解应用的状态码语义，过滤高频"假阳性"以控制成本 |
| **不要过度工程化弹性** | 对于遥测数据，简单的内存批处理通常足够 |
| **渐进式发布捕获问题** | 跨环境层级的渐进式提升提供有价值的验证 |

```
Skyscanner 模式总结：

┌─────────────────────────────────────────────────────┐
│  关键设计决策                                       │
├─────────────────────────────────────────────────────┤
│                                                      │
│  1. 集中路由 + 分布式收集                            │
│     单一 DNS 端点 + Istio 智能路由                   │
│     Gateway (RS) + Agent (DS) 双层架构               │
│                                                      │
│  2. 从 Istio span 生成指标                           │
 "              │
│                                                      │
└─────────────────────────────────────────────────────┘
```

### 要点

Skyscanner 的故事表明，适度规模的平台工程团队可以以相对较低的运营开销在显著规模下成功管理 OpenTelemetry Collector 基础设施。

```
三个参考实现的架构对比：

┌─────────────────────────────────────────────────────────────┐
│                                                              │
│  Adobe (三层)                                                │
│  ┌──────────────────────────────────────────────────┐       │
│  │ App → Sidecar → Deployment → Managed Gateway    │       │
│  │                                    (每信号独立)  │       │
│  └───────────────────────────────────────────────────────┐ │
│  │ → Backend                                              │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                              │
│  Skyscanner (双层)                                           │
│  ┌──────────────────────────────────────────────────┐       │
│  │ App → Gateway (RS)                               │       │
│  │    → Agent (DS, Prometheus 抓取)                 │       │
│  └───────────────────────────────────────────────────────┐ │
│  │ → Backend (OTLP)                                       │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                              │
│  Mastodon (单层)                                             │
│  ┌──────────────────────────────────────────────────┐       │
│  │ App → Collector (每命名空间一个)                 │       │
│  └───────────────────────────────────────────────────────┐ │
│  │ → Backend                                               │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                              │
└─────────────────────────────────────────────────────────────┘

  复杂度: Adobe > Skyscanner > Mastodon
  团队规模: Adobe(中心化团队) > Skyscanner(6人) > Mastodon(1人)
  集群数: Skyscanner(24) > Adobe(多) > Mastodon(2)
  关键启示: 架构复杂度应匹配团队规模和运营能力
```
