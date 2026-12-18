# OTel-Arrow 第二阶段：从高效传输到高效遥测管道

> 原文标题：OTel-Arrow Phase 2: From Efficient Transport to Efficient Telemetry Pipelines
> 原文链接：<https://opentelemetry.io/blog/2026/otel-arrow-phase-2/>
> 发布日期：文中未注明

---

## 核心要点

- OTel-Arrow Phase 1 确立了 OTAP（OpenTelemetry Arrow Protocol）作为高效传输协议，显著降低网络开销
- Phase 2 探索更深层问题：如果 Arrow 不仅用于传输，还作为管道内部的数据表示会怎样？
- OTAP 路径处理成本极低：增加 4 个属性重命名操作仅增加 0.2% CPU（从 6.4% 到 6.6%）
- 近线性扩展：16 核达到 14.6x 加速，单核吞吐量的 16 倍

## 导读

OTel-Arrow 的[第一阶段](https://github.com/open-telemetry/otel-arrow/blob/c6ed105cab28e537bf5c2c81a97e9b63677d3cff/docs/phase1-overview.md)确立了 OTAP——OpenTelemetry Arrow Protocol——作为 OpenTelemetry 的高效传输协议。Apache Arrow 是一种与语言无关的列式内存格式，旨在高效跨系统搬运与处理结构化数据。我们证明了遥测在显著降低网络开销的同时，仍可与 OpenTelemetry 数据模型保持兼容地进行传输。（全文分 9 个小节展开。）

---

[第二阶段](https://opentelemetry.io/blog/2025/otel-arrow-phase-2/)提出了一个不同的问题：如果 Arrow 不仅用作线上传输格式，还作为管道内部的工作表示，会怎样？

遥测数据量正在快速增长，这由更广泛的 OpenTelemetry 采用、更丰富的插桩以及更具动态性的 AI 与 agentic 工作负载共同推动。在这种规模下，删除一个属性、重命名字段、添加元数据、路由信号等常见管道操作，应当成本尽可能低。许多操作简单且重复：如果一个 processor 在一条记录里动了某个属性，它往往会在同一批里许多记录中动同一个属性。

这种模式很适合列式表示。如果遥测能留在紧凑的 Arrow 批次中，让 processor 同时完成重命名属性、富化数据、路由信号，管道就能在每次转换周围少做事，更高效、更可预测地使用 CPU 与内存。我们相信 OTAP 能在帮助 OpenTelemetry 管道更高效地应对下一阶段遥测增长方面发挥重要作用。

> 💡 **译注**：Apache Arrow 是跨语言列式内存格式；OTAP（OpenTelemetry Arrow Protocol）基于 Arrow 传输 OTel 信号，可在网络与管道内部都保持列式形态，减少反序列化、分配与拷贝开销。Collector pipeline 通常以 receiver → processor → exporter 组成。

## 一个为验证 Arrow 路径而构建的 Dataflow Engine

为探索这个想法，我们构建了 OTel-Arrow Dataflow Engine——一个以 OTAP 为管道内主要表示、用 Rust 编写的运行时。它能端到端地消费和产出 OTAP 流，同时通过一条独立的一等公民数据路径支持 [OTLP](https://opentelemetry.io/docs/specs/otlp/)（OpenTelemetry Protocol）。

这种双路径设计让我们能在同一运行时里比较两种模式：保持遥测在 Arrow record batch 里的 OTAP 直通路径，以及在显式边界上做 OTLP 与 OTAP 互转的 OTLP 兼容路径。结论很清楚：当遥测端到端留在 OTAP 路径上时，传输与处理成本显著下降。

OpenTelemetry Collector 是被广泛部署的 OpenTelemetry 管道通用实现。其管道模型围绕 OTLP 形态的内存数据结构构建，这让它灵活且与 OpenTelemetry 数据模型贴合，但在大批量处理时相对昂贵。本工作的目的是测试另一种设计点：一个以 OTAP 为主要数据表示构建的遥测数据面，OTLP 兼容性在显式边界处处理。

Dataflow Engine 采用对 [NUMA 友好](https://www.kernel.org/doc/html/v4.18/vm/numa.html)的[thread-per-core、shared-nothing](https://seastar.io/shared-nothing/)架构。它强调有界 channel 与数据结构，避免在热路径中同步，沿管道传播投递确认，并通过 admin API 支持管道热重配。

我们的基准测试比较了两种管道数据表示的成本：Collector 使用的 OTLP 形态对象模型，以及 Dataflow Engine 使用的 OTAP 表示。同时还评估了基于 Arrow 的处理、更少的转换边界、有界执行以及显式流控等运行时设计选择。

下文中 DFE 指 OTel-Arrow Dataflow Engine，Collector 指 OpenTelemetry Collector 实现。

## 基准测试亮点

第二阶段基准测试旨在回答三个实际问题：

- 把遥测保持在 Arrow 表示里，是否真的让实际管道处理更便宜，还是 OTAP 仅在线上有帮助？
- 若是，运行时架构本身能否随 CPU 核数增加而线性持续扩展这种效率？
- 在同样资源下，OTAP 流相比 OTLP 流能多出多少吞吐？

完整基准矩阵见[交互式基准测试网站](https://open-telemetry.github.io/otel-arrow/compare/)。这里聚焦三张汇总图，呈现最重要的结果。交互网站提供完整视图，包括额外的速率、批次大小、压缩设置、内存行为、网络用量、饱和标记以及测试配置。

### 基准上下文

基准测试用了一种刻意简单的转换操作：把 `exception.type` 这类 log 属性重命名为 `exception.kind`。

这类工作在 OpenTelemetry 管道中频繁出现。团队在语义约定迁移中重命名属性，在把数据发给后端前规整字段，添加环境元数据，或为路由、治理、富化准备遥测。单独看这些操作应当廉价；它们也确实常常廉价。但成本往往来自周围的解码、对象遍历、分配与编码工作，而不是转换本身。

大多数转换基准测试运行在 16 核、118 GiB RAM、Debian GNU/Linux 12 的 Intel Xeon Platinum 8581C 系统上；完整环境详情见[交互式基准测试网站](https://open-telemetry.github.io/otel-arrow/compare/)。这些测试中，被测管道只分配 _单核_，其余核供流量发生器和模拟后端使用。核绑定以保持放置稳定、减少跨组件干扰。扩展与饱和测试使用另一台 64 核、双路 Intel Xeon 8358、1024 GiB RAM 的系统。完整实验设置（包括每条被测管道如何配置背压）见[基准测试文档](https://github.com/open-telemetry/otel-arrow/blob/c6ed105cab28e537bf5c2c81a97e9b63677d3cff/docs/benchmarks.md)。

## 结果一：OTAP 保持处理低成本，背压约束过载

![三张基准汇总图：OTAP 转换随重命名规则增加而增量 CPU 成本很低，更大批次 CPU 使用更低，过载下内存有界](<https://opentelemetry.io/blog/2026/otel-arrow-phase-2/3-takeaways.svg)

图 1：转换基准测试汇总，展示对转换规则数量、批次大小行为以及过载行为的敏感度。

上图汇总了转换基准测试的三个重要观察。

第一个观察是：增加更多重命名动作对 Dataflow Engine 的增量成本非常小。在 200K logs/sec、每条日志约 300 字节时，原生 OTAP 路径从 1 个重命名动作增加到 4 个时，CPU 仅从 6.4% 升到 6.6%。DFE OTLP 路径更贵，因为遥测先要从 OTLP 解码再转成面向 OTAP 的内部表示，但一旦付出这笔转换成本，额外的重命名动作在那里也几乎不增加 CPU。

OTel Collector OTLP 路径代表当前 Collector。它先付出高昂的解码 OTLP proto 成本，之后每个操作再增加 3.75% CPU，4 个操作后总 CPU 达 92.5%。

第二个观察是：在 400K logs/sec 下，更大的批次对每条路径都降低 CPU 成本，但 OTAP 路径受益最大。从每批 256 条时的 21% CPU 降到每批 4096 条时的 7.8%，这正是紧凑、列式、面向批次的表示所预期的行为。

第三个观察关于引擎的过载行为。图中展示的是内存限制 512 MiB 的 Collector OTLP 路径，此设置用于让内存预算与 Dataflow Engine OTLP 路径（在本场景约用 300 MiB）处于同一量级。在此设置下，Collector 内存饱和时急剧增长，而接收吞吐下降。更高的 Collector 内存限制可改善接收吞吐：在 2 倍饱和下，2048 MiB 限制接收约 544K logs/sec，而 512 MiB 限制仅约 128K logs/sec，但平均内存升至约 1.3 GiB。更高的限制让 Collector 在 CPU 饱和时把更多工作留在内存中，改善接收吞吐，但把更多过载成本转到内存使用上。Dataflow Engine 在过载时通过施加背压保持内存有界，让过载变得可见，而不是让内存去吸收。

综合来看，这些结果展示了两种互补效应：OTAP 保持处理成本低并显著受益于批处理，而 Dataflow Engine 的有界执行模型通过背压让过载行为更可预测。

下面两个结果把两个问题分开：首先，Dataflow Engine 运行时在遥测经 OTLP 进入时是否扩展；其次，当同一运行时能留在原生 OTAP 路径上时，能多出多少吞吐。

## 结果二：扩展接近线性

![比较 Dataflow Engine 在 1 到 16 核 OTLP 摄入下实测加速与理想线性扩展的图，16 核时达 14.6x](<https://opentelemetry.io/blog/2026/otel-arrow-phase-2/otlp-scaling.svg)

图 2：OTLP 扩展测试，比较 1 到 16 核的实测加速与理想线性扩展。

第二张图展示 Dataflow Engine 对可用 CPU 核的利用有多好。thread-per-core、shared-nothing 架构避免热路径中的同步原语，因此更多核可转为更多吞吐，协调开销极小。本测试中遥测以 OTLP 进入，意味着每批必须先解码和转换——这是一种刻意选择，用于展示在真实转换成本下的扩展性，而非理想的全 Arrow 工作负载。即便如此，引擎在 16 核上达到 14.6 倍加速，接近理想 16 倍线，总体 1.91M logs/sec。如果单核吞吐为 N，16 核接近 16N。对运维而言，这意味着纵向扩展有效——这与大多数管道已依赖的横向扩展互补。

本结果把运行时问题与协议问题分开。测试中遥测以 OTLP 进入，必须先解码和转换才能处理。即便有这笔转换成本，thread-per-core、shared-nothing 加有界流控的架构仍能有效利用分配到的 CPU 核。对运维而言，实际结果是纵向扩展：更多核带来更多吞吐，效率损失有限。

## 结果三：OTAP 在同一运行时上提供更高吞吐

![比较 Dataflow Engine 上 OTAP 与 OTLP 在不同核数下吞吐的图，OTAP 路径约为 10 到 20 倍吞吐](<https://opentelemetry.io/blog/2026/otel-arrow-phase-2/otap-scaling.svg)

图 3：OTel-Arrow Dataflow Engine 上 OTAP 与 OTLP 路径的吞吐比较。

第三张图在同一 Dataflow Engine、同一核数下比较 OTAP 与 OTLP 吞吐。当输入和输出都是 OTAP 时，引擎不付转换成本——遥测从摄入、处理到导出始终保持 Arrow 原生表示。当输入为 OTLP 时，引擎必须在处理前解码并转换每批，出口处再转回去。这条转换边界就是两条路径的全部差异，移除它让 OTAP 路径在同一运行时上获得约为 OTLP 路径 **10 到 20 倍**的吞吐，具体倍数随核数而异。单核时 OTAP 路径达 2.47M logs/sec，而 OTLP 路径达 121K logs/sec，略超 20 倍。

本结果展示的是移除 OTLP 转换边界的效果。OTAP 避免了沉重的 OTLP 转码，让 Arrow 原生引擎更直接地处理数据。8 核 OTAP 运行受流量发生器限制，预计全饱和吞吐约 16M logs/sec，因此还有向理想扩展靠近的空间。

## 关键结论

这三张基准汇总支撑了第二阶段的主要方向。OTAP 降低了表示遥测的成本。OTel-Arrow Dataflow Engine 在处理中保持这一优势，跨核扩展，并让过载行为可见且受控。对生产遥测管道而言，这种可预测性与原始吞吐同样重要。OTAP 不仅单操作更便宜，还让同一硬件上能跑出高得多的吞吐。

这些比较应被解读为对图中所示特定基准路径与配置的测量，而非对每种可能 Collector 部署的普适断言。完整基准矩阵见[交互式基准测试网站](https://open-telemetry.github.io/otel-arrow/compare/)，供希望查看原始图表与配置细节的读者深入探索。

## 为什么 Arrow 改变了成本模型

基准结果不仅仅是避免序列化。它们展示了遥测处理成本模型的更深层变化。

在面向行、基于 OTLP 的路径中，遥测以 protobuf 字节到达。解码这些字节会把每条遥测记录实例化为一个堆分配对象图，横跨 resource、scope 和各信号记录。processor 遍历并修改这些对象，重新编码把结果转回字节。路上的每一次分配在出口处都变成垃圾。对于属性重命名这类批次统一的操作，这种分配与回收压力可能压过转换本身。这是面向行处理的结构性成本，与具体实现无关。

在 OTAP 原生路径中，遥测可留在 Arrow record batch 里。processor 在紧凑、列式、面向批次的表示上操作，内存局部性更好、分配更少。重复值更自然地分组，压缩有更有利的布局可利用，processor 可在操作契合列式模型时利用 Arrow kernel、字典编码或向量化执行。

简言之，OTAP 不仅减少了网络上的字节数。它更大的机会是降低遥测数据面本身的开销。

下表概览行式 OTLP 与列式 OTAP 两种成本模型的核心差异：

```
  面向行 (OTLP/proto)                    面向列 (OTAP/Arrow)
  ┌──────────────────────┐              ┌──────────────────────┐
  │ bytes 到达           │              │ bytes 到达           │
  │   ↓ 解码             │              │   ↓ 解码             │
  │ 每条记录 = 堆对象图    │              │ 列式 record batch    │
  │ (resource/scope/信号) │              │ (同列连续紧凑)        │
  │   ↓ processor 遍历修改│              │   ↓ processor 对列操作│
  │   ↓ 重新编码          │              │   ↓ 重新编码          │
  │ bytes 发出           │              │ bytes 发出           │
  └──────────────────────┘              └──────────────────────┘
  每次转换 = 分配/回收压力              每次转换 = 列级操作, 局部性好
```

## 当前成熟度

OTel-Arrow Dataflow Engine 已达到在真实环境中可用许多核心能力的成熟度。但更准确地说，它仍处于孵化阶段，而非面向外部用户的生产稳定平台。

项目仍在演进，包括配置格式、API、组件接口与运维语义。现阶段对这些接口面没有稳定性或向后兼容性保证。

用户应把引擎视作用于评估、基准测试并通过反馈塑造的东西。真实使用应限于受控实验；现阶段不推荐用于生产工作负载。

## 结论

OTAP 不只是一种更紧凑的网络格式。当遥测在传输与管道处理中都留在 Apache Arrow 数据模型内时，管道可避免反复的反序列化、对象重建、分配、拷贝与再序列化，同时打开通向向量化处理与更高压缩比的大门。

与基于有界运行时设计的架构结合，这种表示在多个维度带来收益：网络效率、CPU 消耗、内存使用、负载下稳定性以及可控重配。这就是我们相信在遥测量持续增长、可观测性管道被要求在数据到达后端前完成更多工作的当下，Arrow 原生路径是 OpenTelemetry 重要方向的原因。

我们尤其欢迎 OpenTelemetry 社区围绕运行时语义、运维模型、处理 API、管道保证以及 OTAP 原生处理模式提供反馈。我们也对基准测试想法、真实管道设计以及能显著改善吞吐、效率、内存行为或过载处理的配置感兴趣。我们希望用它们挑战自身假设，并把遥测管道的性能与可扩展性门槛抬得更高。

欢迎到 [otel-arrow](https://github.com/open-telemetry/otel-arrow/discussions) GitHub 项目、[#otel-arrow](https://cloud-native.slack.com/archives/C07S4Q67LTF) Slack channel 或相关 OpenTelemetry [SIG 会议 - Arrow](https://github.com/open-telemetry/community/tree/fa6a4b68cf63438b760419124b0abfbe4ae238ed#sig-arrow) 参与讨论。欢迎贡献。对于较大贡献，强烈建议在开始实现前先开 [GitHub issue](https://github.com/open-telemetry/otel-arrow/issues)，并在变更涉及架构、语义或更广生态集成时借助 SIG 讨论尽早获取反馈。

---

## 总结

**关键结论**

- OTel-Arrow Phase 1 确立了 OTAP（OpenTelemetry Arrow Protocol）作为高效传输协议，显著降低网络开销
- Phase 2 探索更深层问题：如果 Arrow 不仅用于传输，还作为管道内部的数据表示会怎样？
- OTAP 路径处理成本极低：增加 4 个属性重命名操作仅增加 0.2% CPU（从 6.4% 到 6.6%）

**行文脉络**

- 一个为验证 Arrow 路径而构建的 Dataflow Engine
- 基准测试亮点
- 结果一：OTAP 保持处理低成本，背压约束过载
- 结果二：扩展接近线性
- 结果三：OTAP 在同一运行时上提供更高吞吐
- 关键结论
- 为什么 Arrow 改变了成本模型
- 当前成熟度

*（本段由正文结构与核心要点自动整理。）*
