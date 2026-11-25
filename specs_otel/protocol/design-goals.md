# OTLP 设计目标

> 原文: https://opentelemetry.io/docs/specs/otel/protocol/design-goals/

## 概述

本文档定义了 OpenTelemetry 遥测数据交换协议（Wire Protocol）的设计目标。这些目标构成了 OpenTelemetry Protocol（OTLP）规范的设计基础与约束条件，阐明了协议设计的核心动机与技术取舍。

---

## 设计目标

我们希望设计一个具备以下特性的遥测数据交换协议：

### 1. 节点互操作性（Interoperability）

协议 MUST 适用于以下所有节点类型之间的通信：

- **instrumented applications**（已插桩的应用程序）：产生遥测数据的服务或进程。
- **telemetry backends**（遥测后端）：接收、存储和处理遥测数据的系统（如 Jaeger、Prometheus、云监控平台等）。
- **local agents**（本地代理）：运行在与应用同一主机或集群中的遥测代理（如 OpenTelemetry Collector 以 agent 模式运行）。
- **stand-alone collectors/forwarders**（独立采集器/转发器）：独立部署的遥测数据采集或转发服务（如以 gateway 模式运行的 OpenTelemetry Collector）。

该目标确保 OTLP 可以在整个遥测数据流水线中端到端使用，无需在各节点间引入额外的协议转换层。

---

### 2. 高可靠性与可观测性（High Reliability and Observability）

协议 MUST 具备：

- **高可靠性的数据交付**（high reliability of data delivery）：在网络或组件出现问题时，尽力保障遥测数据不丢失。
- **清晰的交付失败可视性**（clear visibility when the data cannot be delivered）：当数据无法被交付时，MUST 提供明确的信号或反馈机制，使发送方能感知到交付失败的情况。

该目标要求协议在设计层面支持交付确认（acknowledgement）和错误报告机制，而非采用"fire-and-forget"语义。

---

### 3. 低 CPU 开销（Low CPU Usage）

协议 SHOULD 具备：

- **低 CPU 序列化开销**（low CPU usage for serialization）：将遥测数据结构编码为传输格式时，CPU 消耗 SHOULD 尽可能低。
- **低 CPU 反序列化开销**（low CPU usage for deserialization）：将接收到的传输格式解码回数据结构时，CPU 消耗 SHOULD 尽可能低。

该目标在高吞吐量遥测场景中尤为重要，因为序列化/反序列化可能成为性能瓶颈。

---

### 4. 最小化内存压力（Minimal Memory Pressure）

协议 MUST 在以下场景中对内存管理器施加最小压力：

**Pass-through（透传）场景**：

- 反序列化后的数据生命周期极短（short-lived）。
- 数据在反序列化后须尽快按原样重新序列化后转发。
- 此类短生命周期数据被以高频率创建并丢弃（高频创建/销毁，think telemetry data forwarders）。

该目标要求协议设计尽量减少不必要的内存分配（memory allocations），以降低 GC（垃圾回收）压力，特别是在遥测数据转发器（telemetry data forwarders）这类中间节点的高频处理路径上。

---

### 5. 高效的数据修改能力（Efficient Data Mutation）

协议 SHOULD 支持：

- 对已反序列化的数据进行**高效修改**（efficiently modify deserialized data）。
- 修改后能**再次高效序列化**（serialize again）以继续向下游传递。

> 注意：此目标与上述"最小化内存压力"目标相关，但有所不同。透传场景要求数据"尽快原样转发"，而本目标要求在转发前能够对数据进行修改（如添加/删除属性、重新采样、数据丰富等）。

该目标对于 OpenTelemetry Collector 中的 processor 组件尤为重要，这些组件需要在数据传递链路中修改遥测数据。

---

### 6. 高网络吞吐量（High Throughput in High-Latency Networks）

协议 SHOULD：

- 在**高延迟网络**（high latency networks）中保持**高吞吐量**（high throughput），充分利用可用带宽（within the available bandwidth）。

典型场景：遥测数据源（telemetry source）与后端（backend）通过高延迟网络相连（例如跨地域的 WAN 网络，或云环境中跨可用区的网络路径）。

该目标意味着协议 SHOULD 支持多路复用（multiplexing）或流水线（pipelining）机制，以避免请求-响应往返延迟（RTT）成为吞吐量瓶颈。

---

### 7. 背压信号支持（Backpressure Signaling）

协议 MUST：

- 允许**背压信号传递**（allow backpressure signalling）：消费者（consumer）能够向生产者（producer）发送拥塞信号，使生产者能够感知下游处理能力的限制并作出相应调整（如降低发送速率、在本地缓冲或丢弃低优先级数据）。

该目标是构建可靠遥测数据流水线的关键，防止在后端过载时出现数据洪泛（flooding）问题。

---

### 8. 负载均衡友好性（Load-Balancer Friendly）

协议 MUST：

- 对**负载均衡器友好**（load-balancer friendly），即协议设计 MUST NOT 妨碍流量在基础设施层面的重新均衡（re-balancing）。

该目标确保 OTLP 能够在具有负载均衡器（如 L4/L7 负载均衡、服务网格）的生产环境中正常部署，而不会因协议特性（如长连接粘性、有状态流）导致负载不均衡。

---

## 附录：术语说明

| 英文术语 | 说明 |
|---|---|
| instrumented application | 已通过 OpenTelemetry SDK 或 Agent 进行插桩、能够产生遥测信号（Traces、Metrics、Logs）的应用程序 |
| telemetry backend | 接收、存储和查询遥测数据的后端服务，如 Jaeger（Traces）、Prometheus（Metrics）、Loki（Logs）等 |
| local agent | 与应用运行在同一主机/容器/Pod 中的 OpenTelemetry Collector 实例，通常以 DaemonSet 或 sidecar 形式部署 |
| stand-alone collector / forwarder | 独立部署的采集转发节点，通常作为 gateway 接收来自多个 agent 的数据并汇聚后转发至后端 |
| pass-through | 数据在节点中仅做简单转发而不修改内容的模式，常见于纯转发型 collector |
| serialization / deserialization | 将内存中的数据结构编码为传输格式（序列化）或反向解码（反序列化）的过程；OTLP 使用 Protocol Buffers（protobuf）作为序列化格式 |
| backpressure | 下游系统处理能力不足时，向上游发出的拥塞控制信号，用于协调生产者与消费者之间的速率匹配 |
| load-balancer friendly | 协议特性不会破坏负载均衡器对请求/连接的均匀分配能力 |

---

## 参考资料

- 原始规范文档（GitHub）：[opentelemetry-proto/docs/design-goals.md](https://github.com/open-telemetry/opentelemetry-proto/blob/main/docs/design-goals.md)
- OTLP 规范主页：[opentelemetry.io/docs/specs/otlp/](https://opentelemetry.io/docs/specs/otlp/)
- OpenTelemetry Protocol（OTLP）实现参考：[opentelemetry-proto](https://github.com/open-telemetry/opentelemetry-proto)
