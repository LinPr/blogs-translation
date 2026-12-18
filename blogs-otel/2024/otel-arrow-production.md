# OpenTelemetry Protocol with Apache Arrow 的生产实践

> 原文标题：OpenTelemetry Protocol with Apache Arrow in Production
> 原文链接：<https://opentelemetry.io/blog/2024/otel-arrow-production/>
> 发布日期：文中未注明

---

## 核心要点

- OTel-Arrow 项目的 exporter 和 receiver 组件已正式纳入 OpenTelemetry Collector-Contrib 发布版本
- 支持与 OTLP/gRPC 并存，可无缝替换现有 OTLP exporter
- 将 OpenTelemetry 数据转换为 Apache Arrow record batch（列式存储格式）
- 使用 Arrow IPC（进程间通信协议）嵌入 gRPC stream 传输
- 反向解码 Arrow record batch，还原为原始 OpenTelemetry 数据

## 导读

OpenTelemetry Protocol with Apache Arrow（OTel-Arrow）项目为 OpenTelemetry Collector 提供的 [exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/exporter/otelarrowexporter?from_branch=main) 和 [receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/otelarrowreceiver?from_branch=main) 组件现已包含在 OpenTelemetry Collector-Contrib 发布版本中。本文是我们在 ServiceNow Cloud Observability 使用 OTel-Arrow 组件作为内部遥测数据主要接入路径的部署经验案例研究。（全文分 6 个小节展开。）

---

> 💡 **译注**：OTLP（OpenTelemetry Protocol）是 OpenTelemetry 的标准数据传输协议，基于 gRPC/HTTP 传输遥测数据。Apache Arrow 则是一种列式内存格式，最初用于数据分析场景，这里被借用做遥测数据的压缩传输层，可显著降低网络带宽成本。

自 F5, Inc. 向 OpenTelemetry 项目做出首次贡献以来，包括 F5 在内的社区成员一直在协作推动把 OTel-Arrow 的 exporter 和 receiver 组件打造成一个可靠、高性能的解决方案，用于在真实生产环境中跨昂贵网络链路传输大批量 OpenTelemetry 数据。将这些组件用于内部遥测后，我们观察到的压缩倍数约为未压缩大小的 15 倍到 30 倍（体积缩小到 1/15 到 1/30）。在配置相似的 traces pipeline 下，对 OpenTelemetry Protocol（"OTLP"）与 OpenTelemetry Protocol with Apache Arrow 进行对比，我们观察到压缩率提升了 30%。虽然本研究专门聚焦于 traces 数据，但我们在生产环境中同样观察到了 logs 和 metrics 信号的结果：在相似的 pipeline 配置下，OTel-Arrow 用户相对于 OTLP 可获得 50% 到 70% 的提升。

随着此前实验性结果在生产环境得到验证，OpenTelemetry Protocol with Apache Arrow 的 exporter 和 receiver 已被认为可投入通用使用。

## Exporter 与 receiver 组件

[Apache Arrow](https://arrow.apache.org/) 是 OpenTelemetry 的一个优秀技术依赖，因为这两个项目在诸多方面存在共通之处。与 OpenTelemetry 类似，Apache Arrow 同样具有共享的数据规范、传输协议、跨语言 API 规范，以及由社区为众多运行时环境构建的 SDK。

Apache Arrow 如今已是数据处理行业面向列式数据的标准，因互操作性和性能方面的优势而广受欢迎。下面介绍我们如何利用这一令人兴奋的技术，在 OpenTelemetry Collector 之间架起一座“压缩桥梁”。

这座压缩桥梁由两个 OpenTelemetry Collector 组成，分别承担 exporter 和 receiver 角色；它们同样可以是两组做了负载均衡的 Collector 池。

下图示意了 OTel-Arrow 在两段 Collector 之间充当“压缩桥梁”的数据流向：

```
   上游 Collector                    下游 Collector                    后端
   ┌──────────────┐   OTel-Arrow  ┌──────────────┐   OTLP/gRPC  ┌────────┐
   │ OTLP/gRPC    │   (Arrow IPC  │ otelarrow     │              │Jaeger/ │
   │ receiver      │   over gRPC)  │ receiver      │─────────────▶│Tempo/  │
   │ → processors  │──────────────▶│ → processors  │              │...     │
   │ → otelarrow   │               │               │              └────────┘
   │   exporter    │               │               │
   └──────────────┘               └──────────────┘
```

如 [OTEP 0156 设计文档](https://github.com/open-telemetry/opentelemetry-specification/blob/5239912e97a4df50b206f5fa8241dd6cd8d2dbf8/oteps/0156-columnar-encoding.md?from_branch=main#mapping-otel-entities-to-arrow-records) 所述，exporter 将任意 OpenTelemetry 数据转换为 Arrow record batch。Arrow record batch 是一块具有标准化布局的内存，使其能够跨地址空间和虚拟进程边界交换数据而无需拷贝数据。这种“零拷贝”方式正是 Arrow 能够调用外部函数以及任何能够操作 Arrow record batch 的语言所编译的处理器专用执行“内核”的关键所在。

标准 OpenTelemetry Protocol 数据以 Resource、Scope 以及单个遥测项的层次结构组织。在编码 spans、logs 和 metrics 之前，会先识别出不同的 resource 和 scope 取值，做去重，并作为独立结构编码进 OTel-Arrow record batch。此处还会做其他优化，例如对数据项排序以提升数据局部性。

Apache Arrow 项目为进程间通信（IPC）定义了一套协议。[Arrow IPC](https://arrow.apache.org/docs/format/DissociatedIPC.html) 是一种“解耦”协议，不绑定任何特定传输方式，可用于传输一系列 Arrow record batch。Apache Arrow 自身有一套带观点的 RPC 框架——Arrow Flight，但出于我们的目的，更自然的做法是把 Arrow IPC 嵌入 gRPC 流中，从而复用 OpenTelemetry Collector 既有的 gRPC 配置、服务、鉴权扩展以及插桩。这一设计让我们既能受益于高度优化的 Arrow IPC 函数（用于压缩和编码连续的 record batch），又能提供与 OTLP/gRPC 服务配置的即插即用兼容性。

OTel-Arrow receiver 会应用逻辑反向逆转 Encoder 所做的转换，重建出与原始等价的数据，交给 OpenTelemetry Collector pipeline 中的下一个组件消费。我们预计未来在 OpenTelemetry 中端到端使用 Arrow（从 SDK 到 processors）会带来更多收益，但那是后续文章的话题。

## 性能与可扩展性

用户和服务提供商可受益于把 OTel-Arrow exporter 和 receiver 组件作为 OpenTelemetry Collector 核心 OTLP gRPC exporter 和 receiver 组件的“直接替换”方案。相对于使用 OTLP/gRPC、大批量以及 Zstd 压缩所能取得的最佳结果，用户可预期网络带宽下降 30%-70%。

我们深知出色的压缩是一项收益，而网络成本是可观测性总成本中的主要因素，但用户同样期望其遥测采集基础设施具备可靠性、可扩展性和可观测性。

我们在 ServiceNow Cloud Observability 的生产环境中使用 OTel-Arrow 组件运行 OpenTelemetry Collector 已超过一年，作为收集内部遥测的主力 agent，并将所学反哺到 OTel-Arrow 组件以及 OpenTelemetry Collector 本身的改进中。

下面简要介绍我们使用 OTel-Arrow 组件调优 OpenTelemetry Collector、实现可靠可扩展遥测投递的若干方式。

## OTel-Arrow exporter

OTel-Arrow 的 exporter 与 receiver 一对设计上与核心 OTLP/gRPC exporter、receiver 一对功能等价，以便用户能够在这些组件之间切换。OTel-Arrow 组件最初正是从这些组件派生而来，且二者都支持在一个组合服务中同时处理 OTLP/gRPC 请求与 OTel-Arrow。

OTel-Arrow exporter 组件从一次携带一批 OpenTelemetry traces、logs 或 metrics 的同步 export 调用开始翻译 OpenTelemetry 数据。export 上下文包含标准 gRPC 元数据，包括 deadline、trace context 以及每请求头部，所有这些上下文都会穿过 OTel-Arrow 流。请求被分发到某个流之后，调用方会等待响应或 deadline 到期再返回。

每个 OTel-Arrow 流维护内部状态，包括 schema、字典以及可供后续流请求引用的相关数据。流请求由两端组件按顺序依次编码和解码，使其能够维护正确状态，这也限制了单条流能够处理的数据量。增加 exporter 流的数量可提升吞吐，但每条流都有一定开销，因此从压缩效果看通常流数越少越好。

OTel-Arrow 流是 gRPC 流，对应到 HTTP/2 流。流的生存期受多种因素影响，包括中间负载均衡器协商的限值。OTel-Arrow exporter 自身支持最大流生存期配置，会按周期自动重启流。流生存期越长压缩效果越好，但收益递减。

OTel-Arrow exporter 使用 Collector 内置的面向 gRPC exporter 的配置机制（例如 endpoint、headers、TLS），并使用 Collector 标准的 exporter 能力，包括队列、重试和超时行为。由于这些组件有诸多共通之处（包括 endpoint 配置），用户可以在 Collector 配置中用 OTel-Arrow exporter 直接替换既有 OTLP exporter，而不必做大量重配置。

示例配置：

```yaml
exporters:
  otelarrow:
    endpoint: collector.local:4317
    tls:
      insecure: true
    arrow:
      num_streams: 1
```

## OTel-Arrow receiver

OTel-Arrow receiver 组件管理进入的 OTel-Arrow 流。receiver 通过每流一对异步 reader/writer 线程协调一个异步过程。pipeline 操作使用独立 worker 线程执行，使每条流都能最大化吞吐。receiver 会尽可能多地并发处理工作，但受若干限值约束。有两个主要配置参数控制 OTel-Arrow receiver 的内存使用。

第一个限值约束活跃流（包括 schema、字典及相关数据）使用的总内存。当达到该内存限值时，receiver 会以 resource-exhausted 状态码终止该流。这能保护 receiver 不因意外的庞大流内存需求而耗尽内存。

第二个限值约束进入 pipeline 的数据量，同时覆盖 OTLP 与 OTel-Arrow 两条数据通路。当达到该限值时，单个请求或流要么阻塞要么立即失败，具体由“并发等待者数量上限”决定。准入限值用于保护 receiver 不会因 pipeline 停滞而耗尽内存。

我们建议使用这些限值来控制 OTel-Arrow pipeline 的内存，而不是使用标准的 memory-limiter processor。通过标准 gRPC 设置还能获得其他有助于内存和负载均衡的限值，包括 gRPC 消息大小上限、每连接流数上限以及 keep-alive 上限。

当单个 receiver 的负载过大时，我们建议使用外部 HTTP/2 负载均衡器，以便对连接数、流数和连接生存期施加限制。

示例配置：

```yaml
receivers:
  otelarrow:
    protocols:
      grpc:
        max_recv_msg_size_mib: 16
      arrow:
        memory_limit_mib: 128
    admission:
      request_limit_mib: 128
```

## OTel-Arrow 流中的批处理与背压

批大小对压缩性能影响重大。较大的批次通常能获得更好的压缩，但这一提升有代价。更大的批次需要更多内存、消耗更多 CPU，并给 pipeline 增加网络与 CPU 延迟，因此这些因素需要权衡。OpenTelemetry Collector 用户有若干 batching 选项可选，这些选项又与并发、队列和持久化等其它可用选项相关联。

对于从其他来源接收数据、并通过 OTel-Arrow exporter 导出的 gateway collector，我们推荐使用完全同步的请求路径：调用方在释放原始数据之前需等待 pipeline 确认其请求。这样，当单条流饱和时，延迟和内存占用会随着 pipeline 处理更多数据而上升。这种响应被称为“背压”（back-pressure），类似于物理管道中的压力。背压让遥测生产者在 pipeline 出现问题时有所感知，使其有机会在另一条连接上重试，并让服务运营方有机会基于内存利用率自动扩容实例数以应对负载增长。

详情参见 OTel-Arrow exporter 的[批处理与背压文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/f4661d486acbbef5c4fb071adafe5818035d2512/exporter/otelarrowexporter/README.md?from_branch=main#batching-configuration)。

## 性能

在 ServiceNow Cloud Observability，我们评估了作为内部 traces 与 logs 数据网关运行的 OpenTelemetry Collector。我们使用一条内部 traces pipeline 做了一系列实验，该 pipeline 在采样后平均每秒写入 50 万至 60 万 spans，通过 OTel-Arrow 桥接，以约 250–300 MB/秒的压缩数据速率导出。我们利用 OTel-Arrow exporter 和 receiver 内置的 OpenTelemetry 插桩，从压缩率、失败率和中位延迟三个维度量化 pipeline 性能。

实验设置如下图所示。数据从左向右流动：被 OpenTelemetry 插桩的应用通过 OpenTelemetry 标准 OTLP over gRPC、以轮询负载均衡方式将遥测数据生产到一组 gateway collector 部署中。gateway collector 应用多种 processor，包括上文所述的 concurrent batch processor，随后接 OTel-Arrow exporter。

![一组 gateway collector 把数据发送到负载均衡器，再到后端服务。](<https://opentelemetry.io/blog/2024/otel-arrow-production/setup.png)

在桥接的另一侧，一组 Envoy 负载均衡器在终结 TLS 之后把流分配到一组运行 OTel-Arrow receiver 的 collector 上。我们对 Envoy 使用轮询配置，因为我们发现对于长生存期流的均衡，轮询策略表现优于最少连接策略。我们将 Envoy 与 OTel-Arrow receiver 的 HTTP/2 `max_concurrent_streams` 都设为 1 以改善负载均衡。

该 pipeline 是完全同步的：发端的 OTel SDK 以及所有中间 pipeline 阶段都会等待后端对每个请求做出响应。两组 collector 都未配置重试，而是由 OpenTelemetry SDK 来做重试。

### 实验方法

由于这些实验是在线上生产系统上进行，且 OTel-Arrow 桥接是端到端 pipeline 的一部分——还包含其他已配置的 processor 以及一个专有后端等变量——因此这些结果仅用于说明压缩性能的相对提升以及大批量遥测传输的成本优势。

下面每个实验试次的时长为两小时，并在所测配置下至少运行一小时后再开始采样。一次试次要被视为有效，其平均成功率必须高于 99.95%，且 pipeline 中位延迟低于 3 秒。在所测配置下，gateway Collector 实例组在采样后每秒接收约 35,000 spans，每 vCPU/秒导出约 7,000 spans。gateway collector 由 Kubernetes 水平 Pod 自动扩缩容策略管理，目标 CPU 利用率为 60%。

OTel-Arrow 组件通过 `otelcol_exporter_sent`、`otelcol_exporter_sent_wire`、`otelcol_receiver_recv` 与 `otelcol_receiver_recv_wire` 指标，针对 OTLP 与 OTel-Arrow 两种协议一致地报告压缩与未压缩字节数，实验结果以基于 ServiceNow Cloud Observability 指标查询的时序查询形式给出。这些指标被打上 gRPC 方法名标签，便于在生产环境中监控压缩性能。

例如，exporter 观测到的压缩倍数按每个 export 方法用如下查询计算：

```text
with
    uncompressed = metric otelcol_exporter_sent
        | rate
        | group_by ["method"], sum;
    compressed = metric otelcol_exporter_sent_wire
        | rate
        | group_by ["method"], sum;
join uncompressed / compressed
```

我们以“缩减倍数”（reduction factor）而非“压缩比”来表达压缩数据，这样数值越大表示性能越好。压缩比可按缩减倍数的数学倒数计算：例如倍数为 20 表示结果缩小到 1/20，对应压缩比为 5%。

本次测试使用的是 OpenTelemetry Collector 及 OTel-Arrow 组件的 0.105.0 版本。

### 实验：压缩与流生存期的关系

本实验改变 OTel-Arrow exporter 的最大流生存期。假设是：流生存期越长，压缩越好——这与我们初期发现一致，因为更长的流拥有更多数据，也就带来更大的压缩空间。本实验中，4000–5000 spans 的批次被压缩到 250–300KiB 左右。

我们测试了 5 个最大流生存期取值，从 3.75 秒到 4 分钟不等，并观察到了流生存期与压缩之间预期的关系。流生存期超过 4 分钟未做测试，原因仅仅是所测 OTel-Arrow receiver 的 gRPC keepalive 设置将流生存期限制在 5 分钟。

| 流生存期 | Exporter 缩减倍数 |
| --------------- | ------------------------- |
| 3.75s           | 15.6                      |
| 15s             | 16.3                      |
| 1m              | 16.9                      |
| 2m              | 17.2                      |
| 4m              | 17.1                      |

类似数据在 OTLP 协议下的平均缩减倍数为 12.0。

OTel-Arrow exporter 观测到的压缩缩减倍数通常比 receiver 观测到的高出约 1%，因为虽然两端观测到的压缩数据相同，但桥接两侧的未压缩大小由于 OTLP Resource 与 Scope 层次结构内部的去重而不同。例如，在 1 分钟生存期测试中，exporter 把数据缩减了 16.9 倍，而 receiver 仅把数据扩展了 16.8 倍——因为未压缩大小发生了变化。

### 实验：压缩与批大小的关系

在另一项实验中，我们改变上文所述 concurrent batch processor 使用的批大小参数。众所周知，更大的批大小能改善压缩，但也会提升内存占用和 pipeline 延迟。通常后端服务对请求大小有上限，这会限制增加批大小的收益。

我们将 OTel-Arrow 桥接与配置相似的 OTLP traces pipeline 做了对比。可以看到，OpenTelemetry Protocol with Apache Arrow 使网络带宽下降约 30%。

| 批大小参数（min、max span 数） | OTel-Arrow Exporter 平均缩减倍数 | OTLP Exporter 平均缩减倍数 |
| ------------------------------------------- | -------------------------------------------- | -------------------------------------- |
| 1000–1250                                   | 16.4                                         | 11.9                                   |
| 2000–2500                                   | 17.2                                         | 12.0                                   |
| 4000–5000                                   | 17.7                                         | 12.2                                   |

### 实验：与 OTLP 的差分成本对比

我们在项目启动时的一个假设是：对用户而言，发送大批量遥测数据带来的压缩收益将超过编码所占用的额外计算资源成本。我们尤其关心桥接 exporter 一侧的这个指标，因为它影响着用户向服务提供商发送遥测的总可观测性成本。这里我们把发送标准 OTLP 数据的成本与发送 OTel-Arrow 数据的成本做了对比。

OTel-Arrow exporter 相比 OTLP exporter 占用的内存略多，但这一差异不是成本的主要驱动因素：包括垃圾回收在内的其他因素使二者所需内存量相近，而且在所测机型上内存成本仅为 CPU 成本的 10%。

我们关心的是比较两种 exporter 配置下的成本、vCPU·小时数以及发送的遥测 GiB·小时数。在云计算环境中，1 个 vCPU·小时的价格通常低于 1 GiB 出公网流量的成本。我们估计，1 vCPU·小时通常是 1 GiB 出口成本的 1/4 到 1/2。

按此逻辑，OTel-Arrow 桥接在 vCPU·小时数差值与 GiB 出口差值的对比上是经济的。例如，在一次试次中 OTel-Arrow exporter 平均使用 77.0 vCPU，并以 107 GiB/小时的速率导出。在另一次聚合数据量相近的试次中，OTLP exporter 使用 53.7 vCPU、导出 143 GiB/小时。在大多数云计算协议中，23 vCPU·小时的成本远低于 36 GiB·小时的成本，因此采用 OpenTelemetry with Apache Arrow 桥接将降低遥测传输的总成本。

## 总结

我们报告了若干 OTel-Arrow exporter 配置的性能，每种配置相对 OpenTelemetry OTLP 编码都提供了显著的压缩收益，且没有牺牲可靠性或可扩展性。使用 ServiceNow Cloud Observability 的内部 traces 与 logs 数据，OTel-Arrow 取得了相对未压缩数据缩小 15 到 30 倍的压缩缩减，通常比 OTLP 协议节省 30% 到 50% 的网络带宽。

这只是 OpenTelemetry Protocol with Apache Arrow 项目的开端。我们预计会将 Apache Arrow record batch 处理的收益进一步延伸到 OpenTelemetry Collector pipeline 之中。我们期待一个端到端的 OpenTelemetry Protocol with Apache Arrow pipeline，其整体成本将大幅降低——OpenTelemetry SDK 直接产出该格式，遥测 processors 可基于 Apache Arrow 库编写。

更重要的是，我们已经表明 OTel-Arrow 桥接今日就能降低整体遥测成本。OpenTelemetry Protocol with Apache Arrow 已可投入生产使用。我们邀请用户和遥测系统采用 OpenTelemetry Protocol with Apache Arrow 组件以获得更低成本的遥测传输。如果你对此感兴趣并希望看到 OpenTelemetry 与 Apache Arrow 之间更多集成，欢迎加入我们的社区或在我们的[项目仓库](https://github.com/open-telemetry/otel-arrow)提 issue。
