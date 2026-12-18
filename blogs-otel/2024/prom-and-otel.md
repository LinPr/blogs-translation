# Prometheus 与 OpenTelemetry —— 更好地协同

> 原文标题：Prometheus and OpenTelemetry - Better Together
> 原文链接：<https://opentelemetry.io/blog/2024/prom-and-otel/>
> 发布日期：文中未注明

---

## 核心要点

- 无需 N+1 管理实例（传统分片需要额外的聚合实例，内存开销翻倍）
- 采用 Pull 模型：Prometheus Server 主动抓取配置的 targets
- 提供完整的监控解决方案：时序数据库 + 采集客户端 + Web UI + 告警
- 定义了 Prometheus text-based exposition format 数据格式

## 导读

![一位手持火炬的希腊神明形象，搭配 Prometheus logo 和 OTel logo](<https://opentelemetry.io/blog/2024/prom-and-otel/Prom-and-otel-logos.png)（全文分 4 个小节展开。）

---

[Prometheus](https://prometheus.io/) 和 [OpenTelemetry](https://opentelemetry.io/docs/what-is-opentelemetry/) 这类工具帮助我们监控复杂分布式系统的健康度、性能和可用性。二者都是 [Cloud Native Computing Foundation (CNCF)](https://www.cncf.io/) 旗下的开源项目——但它们各自在可观测性中扮演什么角色？

OpenTelemetry（简称 OTel）是一个厂商中立的开源标准，用于插桩、生成、采集和导出遥测数据。Prometheus 则是可观测性领域的常青树，被组织广泛依赖用于监控和告警。

虽然 Prometheus 和 OTel 都会产出指标（metrics），但二者的差异与共性内容繁多，不在本文讨论范围之内。相反，我们想展示 OTel 如何支持 Prometheus，尤其是在 Kubernetes 环境下。你将了解到：

- 如何使用 OTel Collector 的 [Prometheus Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/dbdb56d285d860849323346d58c83b14c1ed6c62/receiver/prometheusreceiver?from_branch=main) 接入 Prometheus 指标。
- 通过 OTel 原生选项（如 K8s cluster receiver 和 Kubelet stats receiver）替代性地采集 Prometheus 指标。

我们还将深入技术细节，了解 OTel Operator 的 Target Allocator（TA），并学习：

- 如何把它用于 Prometheus 服务发现。
- 它如何确保 Prometheus target 的均匀分配。

## OTel 与 Prometheus

由于 OTel 主要聚焦可观测性中的插桩部分，它不提供存储遥测数据的后端；你需要把数据转发给某个后端厂商来做存储、告警和查询。

> 💡 **译注**：Signal（信号）在 OpenTelemetry 语境下指 traces、metrics、logs、profiles 这几类遥测数据；OTel 本身只负责生成与采集这些信号，存储和查询交给后端。

Prometheus 既是指标数据格式，也是用于存储指标并基于这些指标做告警的后端。下表对比了二者在 Kubernetes 环境中的角色。

| 维度 | OpenTelemetry | Prometheus |
| --- | --- | --- |
| 主要用途 | 插桩、生成、采集、导出遥测数据 | 存储指标、查询和告警 |
| 数据模型 | traces、metrics、logs、profiles | 指标 |
| 抓取模型 | 通常通过 OTLP “推送” | 主动“拉取”（scrape） |
| 后端 | 不提供 | 提供存储与查询 |

Prometheus 生态通常使用 Prometheus exporter 暴露指标，再由 Prometheus server 主动拉取。而 OTel 既能以 Prometheus exposition format 暴露指标，也能通过 OTLP 把指标推送到 collector 或后端。

## 使用 OTel Collector 采集 Prometheus 指标

### 方法一：Prometheus Receiver

OTel Collector 的 [Prometheus Receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/dbdb56d285d860849323346d58c83b14c1ed6c62/receiver/prometheusreceiver?from_branch=main) 让 Collector 可以像 Prometheus server 一样抓取 Prometheus 指标。其工作方式与 Prometheus 的拉取模型一致：按配置的 scrape interval 主动拉取 target，然后通过 Collector pipeline 把指标转发出去。

下图示意了 Prometheus Receiver 在数据流中的位置：

```
   Prometheus exporter          OTel Collector                后端
   ┌──────────────┐   scrape    ┌──────────────────┐   OTLP   ┌────────┐
   │ /metrics      │◀───────────│ prometheusreceiver │─────────▶│Tempo/  │
   │ (应用/中间件)  │            │ → processor        │          │PromQL  │
   └──────────────┘            │ → exporter         │          └────────┘
                                └──────────────────┘
```

示例配置：

```yaml
receivers:
  prometheus:
    config:
      scrape_configs:
        - job_name: 'my-app'
          scrape_interval: 15s
          static_configs:
            - targets: ['my-app.default.svc.cluster.local:9090']

exporters:
  otlp:
    endpoint: 'backend.local:4317'

service:
  pipelines:
    metrics:
      receivers: [prometheus]
      exporters: [otlp]
```

### 方法二：OTel 原生 K8s Receiver 与 Kubelet Stats Receiver

除了用 Prometheus Receiver 复用现有 Prometheus exporter 之外，OTel 还提供了原生用于 Kubernetes 指标采集的 receiver：

- **K8s Cluster Receiver**：采集 Kubernetes 集群级别的指标，如 Pod 数量、Deployment 状态、节点状态等。
- **Kubelet Stats Receiver**：从每个节点的 Kubelet 采集容器和 Pod 的 CPU、内存、磁盘等资源指标。

这两种 receiver 不依赖 Prometheus exposition format，而是直接调用 Kubernetes API 或 Kubelet API，因此可以减少抓取链路上的格式转换开销。

## 深入了解 OTel Operator 的 Target Allocator

[OpenTelemetry Operator](https://github.com/open-telemetry/opentelemetry-operator) 是一个 Kubernetes Operator，用于在集群中管理 OTel Collector。其中的 Target Allocator（TA）组件专门解决 Prometheus 指标采集中的服务发现与负载分配问题。

### Target Allocator 的作用

在传统 Prometheus 部署中，每个 Prometheus 实例都要独立做服务发现并抓取所有 target，难以水平扩展。Target Allocator 把“发现 target”和“抓取 target”这两个职责解耦：

1. TA 负责发现所有需要抓取的 target（通过 Kubernetes 服务发现等机制）。
2. TA 把这些 target 在多个 OTel Collector 实例之间做均匀分配。
3. 每个 Collector 只抓取分配给自己的 target，并通过 Prometheus Receiver 把指标转发出去。

下图示意了 Target Allocator 在多个 Collector 之间分配 target 的方式：

```
                  ┌────────────────────────┐
                  │   Target Allocator     │
                  │  （服务发现 + 分配）   │
                  └──────────┬─────────────┘
                              │ 分配 target
            ┌─────────────────┼─────────────────┐
            ▼                 ▼                 ▼
   ┌──────────────┐   ┌──────────────┐  ┌──────────────┐
   │ Collector #1 │   │ Collector #2 │  │ Collector #3 │
   │ prometheus   │   │ prometheus   │  │ prometheus   │
   │ receiver     │   │ receiver     │  │ receiver     │
   └──────────────┘   └──────────────┘  └──────────────┘
```

### 均匀分配 target

Target Allocator 通过 hash 算法或一致性哈希把每个 target 稳定地映射到某个 Collector 实例。当 Collector 实例数变化（扩缩容）时，TA 会重新分配，尽量减少 target 迁移量，从而避免重复抓取或漏抓。

这种模式让 Prometheus 指标采集具备水平扩展能力：增加 Collector 实例就能分担更多 target，而不必让单个实例抓取所有数据。

## 小结

Prometheus 和 OpenTelemetry 并不是二选一的关系，而是可以协同工作的：OTel 提供统一的插桩与采集层，Prometheus 提供成熟的指标存储与查询后端。通过 OTel Collector 的 Prometheus Receiver 或原生 K8s receiver，加上 OTel Operator 的 Target Allocator，你可以在 Kubernetes 中构建一个既兼容 Prometheus 生态、又能水平扩展的指标采集链路。

如果你想进一步了解，可以参考 OTel Collector 与 OTel Operator 的官方文档，或在 [CNCF Slack](https://slack.cncf.io/) 的 `#otel-operator` 频道与社区交流。

---

## 总结

**关键结论**

- 无需 N+1 管理实例（传统分片需要额外的聚合实例，内存开销翻倍）
- 采用 Pull 模型：Prometheus Server 主动抓取配置的 targets
- 提供完整的监控解决方案：时序数据库 + 采集客户端 + Web UI + 告警

**行文脉络**

- OTel 与 Prometheus
- 使用 OTel Collector 采集 Prometheus 指标
- 深入了解 OTel Operator 的 Target Allocator
- 小结

*（本段由正文结构与核心要点自动整理。）*
