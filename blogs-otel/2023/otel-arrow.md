# 使用 OpenTelemetry Protocol with Apache Arrow 实现遥测流量 10 倍压缩

> 原文标题：Achieve a 10x Reduction in Telemetry Traffic Using OpenTelemetry Protocol with Apache Arrow
> 原文链接：<https://opentelemetry.io/blog/2023/otel-arrow/>
> 发布日期：2023 年

---

## 核心要点

- 该协议在压缩后可将遥测数据流量减少 10 倍，相比启用 Zstandard (zstd) 压缩的现有 OTLP 协议提升 40% 的压缩效率，特别适合通过互联网传输大量遥测数据
- 该协议设计为 OTLP 的补充方案，专门针对大规模遥测数据场景
- 小批次（10 spans）：提升 10-20%
- 中批次（100 spans）：提升 30-50%
- 大批次（1000+ spans）：提升 40-60%
- Traces：2x 压缩提升

## 导读

我们很高兴地发布 **OpenTelemetry Protocol with Apache Arrow**，它基于 [Apache Arrow](https://arrow.apache.org/)——一种用于开发分析应用的列式内存格式。这种集成在压缩后可将遥测数据流量降低 10 倍，相比启用了 [Zstandard (zstd)](https://facebook.github.io/zstd/) 压缩的最佳现有 OpenTelemetry Protocol（OTLP）配置，提升了 40%。因此，这种新协议成为通过互联网传输遥测数据的最佳选择。我们还很高兴地宣布，[opentelemetry-collector-contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib/) 仓库中已发布一对支持该协议的新 receiver/exporter。该协议旨在补充 OTLP 在大遥测数据量场景下的不足，经过了两年的讨论与开发。它是 [F5](https://f5.com)、[ServiceNow Cloud Observability](https://www.servicenow.com/products/observability.html) 以及 OpenTelemetry 社区众多技术领导者（见[捐赠](https://github.com/open-telemetry/community/issues/1332)）的协作成果。压缩收益显著：对于大多数工作负载，**压缩效率提升 40%**，对于包含共享属性的多变量指标（multivariate metrics）的工作负载，提升更为明显。OpenTelemetry Protocol with Apache Arrow 集成的一个亮点是其无缝适配能力。在典型部署中，引入它不需要做大的改动，用户只需重新部署一个新版本的 OpenTelemetry Collector 并微调配置即可。（全文分 5 个小节展开。）

---

这种新协议将成为遥测数据处理未来进步的基石，并总体上促进与现代遥测后端的更好集成。

> 💡 **译注**：Apache Arrow 是一种跨平台的列式内存格式，零序列化开销，被广泛用于数据分析、数据库等领域。将其引入 OTel，可以让遥测数据从采集到后端存储全程以列式格式流动，避免反复序列化/反序列化，并显著提升压缩率。

## 为什么需要新协议？

遥测数据的增长是不可否认且迅速的。这种激增源于几个因素：

- 设备和传感器的激增
- 从单体应用部署转向容器和 serverless 函数等更细粒度的形式
- 对数据驱动和 AI 驱动技术的日益依赖

随着遥测数据日益分散，工作负载变得与位置无关，横跨数据中心、云和边缘。这种分布放大了跨互联网优化遥测传输的紧迫性。随着生态系统的演变，端到端优化和对齐遥测流水线各组件的需求变得更加突出。

OpenTelemetry Protocol with Apache Arrow 应运而生，是满足这一日益增长需求的关键方案。

![OpenTelemetry + Apache Arrow Logos](<https://opentelemetry.io/blog/2023/otel-arrow/otel-arrow.png)

历史上，当遥测数据量适中时，其网络表示并不构成重大问题。这类数据通常使用各种序列化框架封装为结构化对象。直到最近，OpenTelemetry 主要支持 JSON 或更常用的基于 protobuf 的二进制格式来传输 metrics、logs 和 traces。这种选择（尤其是 protobuf）在简单性、数据表示效率和性能之间提供了良好的平衡，特别是在网络上传输低到中等量的复杂遥测对象时。

然而，在后端，这些数据通常以列式格式存储，以优化压缩率、数据检索和处理效率（见图 1，对比行式与列式数据表示）。在整个流水线中过渡到端到端的列式表示，简化了遥测传输与后端之间的接口。此外，它还减少了遥测数据传输所需的网络带宽。OpenTelemetry Protocol with Apache Arrow 对 metrics、logs 和 traces 使用列式表示，从而显著节省网络费用。

```
行式表示（protobuf/JSON）              列式表示（Apache Arrow）
┌──────────────────────────┐         ┌──────┬──────┬──────────┐
│ Span A: {name, dur, attr} │         │ name │ dur  │  attr    │
│ Span B: {name, dur, attr} │   ───▶  │  A   │ ...  │  ...     │
│ Span C: {name, dur, attr} │         │  B   │ ...  │  ...     │
└──────────────────────────┘         │  C   │ ...  │  ...     │
                                     └──────┴──────┴──────────┘
   每条记录独立序列化                    同列数据类型一致，
   重复字段名，压缩率低                  字典编码/压缩率更高
```

![Visualization how column-oriented representation achieves higher compression rates and is more CPU friendly compared to a row-oriented representation](<https://opentelemetry.io/blog/2023/otel-arrow/row-vs-columnar.png)
图 1：内存表示：行式 vs 列式数据。

为了进一步优化 OTel 实体批次的传输，这种新协议使用 gRPC 流来高效利用字典编码。批次之间的大量文本数据是冗余的——属性名和值经常重复。Apache Arrow 支持字典编码，面向流的协议允许我们只在连续批次之间发送这些字典的增量（delta）。这些技术增强了协议的可压缩性。

另一个低效之处在于 OTel 数据模型处理多变量指标的方式。目前，缺少一种简洁的方法来报告一批具有共享属性的指标而不冗余地复制这些属性。在特定场景下，这种冗余对网络带宽和整体资源利用率造成了不当压力。我们新设计的协议通过提供多变量指标的增强表示来解决这一问题。在某些场景下，我们看到了相比 OTLP 高达 7 倍的压缩改进，且无需客户端修改。未来的客户端 SDK 可以无缝地暴露这一增强，从而为应用带来更好的结果。

下面的热力图展示了，在不同批次大小和连接时长（表示为每个流的批次数）组合下，这种新协议相比 OTLP（两者都使用 zstd 压缩）的额外压缩增益百分比。这里使用的数据来自生产环境中捕获的 span 流量。在大多数情况下增益都很可观。还值得注意的是，相比 OTLP+zstd，这些增益在中等大小的批次（例如每批 100 和 1000 个 span）中更为显著，这使得该协议也适用于必须最小化批处理引入额外延迟的场景。几乎没有哪种场景下微批次（例如每批 10 个 span）会使 Arrow schema 的开销过高到不可接受，列式表示的优势变得微不足道。在其他情况下，这种初始开销在头几批之后就会被迅速抵消。列式组织也更有利于压缩。对于非常大的批次大小，只要压缩窗口足够大，zstd 表现优异，但即使在这种情况下，新协议仍然更优。如前所述，对于主要包含多变量指标的流量，这些压缩增益可能更高。

![Avg % of Compressed Size Improvement of OpenTelemetry Protocol with Apache Arrow over OTLP](<https://opentelemetry.io/blog/2023/otel-arrow/average-improvement-heatmap.png)

进步不止于此。在项目的后续阶段，我们计划利用列式布局，在扩展的、原生支持新 Arrow 流水线的 OpenTelemetry Collector 架构中显著提升数据处理速度。根据我们的概念验证，我们预计这个更新后的 collector 的数据处理速度至少提升一个数量级。

这些不同的低效和对齐偏差，正是我们支持新的 OpenTelemetry Protocol with Apache Arrow 作为现有 OpenTelemetry Protocol 替代方案的理由。我们选择利用广为人知的 Apache Arrow 项目来实现这种新的列式表示，带来了诸多优势。Apache Arrow 在数据库和数据流处理领域非常高效且被广泛采用。其丰富的生态系统拥有一系列强大的库和工具，从 Parquet 桥接到 DataFusion 等查询引擎。这些资源可以加速创新特性的引入，使 OpenTelemetry 更紧密地与日益转向 Apache Arrow 的现代数据流水线对齐。

该协议规范见 [OTEP 0156](https://github.com/open-telemetry/opentelemetry-specification/blob/5239912e97a4df50b206f5fa8241dd6cd8d2dbf8/oteps/0156-columnar-encoding.md?from_branch=main)。编码/解码函数的参考实现见 [open-telemetry/otel-arrow](https://github.com/open-telemetry/otel-arrow)。

## 如何在我的部署中使用 OpenTelemetry Protocol with Apache Arrow？

在项目的初始阶段，我们的主要目标是优化两个 collector 之间的通信。这常见于遥测流量在通过一个或多个 collector 后再跨互联网转发到后端处理的场景。鉴于 OpenTelemetry Protocol with Apache Arrow 比原始 OTLP 更复杂，将其限定在两个 collector 之间提供了一个更容易实现的目标，并减少对更广泛生态系统的潜在干扰。现有的客户端 SDK、processor、receiver 和 exporter 可以继续无缝工作。只需重新配置两个 collector 之间的 exporter 和 receiver。直接收益是网络带宽的降低，从而直接节省网络成本（metrics 最多 7 倍，logs 和 traces 2 倍）。关于此部署的详细说明，请点击[构建 collector](https://github.com/open-telemetry/otel-arrow/blob/7e6a02a7dc83fabb627dcb5f0f9131cc936dab8a/collector/BUILDING.md?from_branch=main)。

![Internet Traffic Reduction](<https://opentelemetry.io/blog/2023/otel-arrow/traffic-reduction.png)

一如既往，没有放之四海而皆准的解决方案。资源有限或生成遥测数据很少的部署应继续使用基于 OTLP 的标准 collector。此外，OpenTelemetry Protocol with Apache Arrow 需要支持双向 gRPC 流以及一定程度的批处理才能充分受益于列式表示。这使得该方案在某些特定场景下不适用。还需注意的是，在项目的这一阶段，collector 中的 CPU 和内存使用量预计会有小幅增加。这是由于自动将 OTLP 对象转换为 OpenTelemetry Protocol with Apache Arrow 对象的开销。然而，在项目的后续阶段，这种开销将被完全消除。

```
┌──────────────┐      ┌─────────────────┐      ┌─────────────────┐      ┌──────────────┐
│  应用 + SDK   │ ───▶ │  OTel Collector  │ ───▶ │  OTel Collector  │ ───▶ │  遥测后端      │
│ (发出 OTLP)   │ OTLP │  (边缘)          │ Arrow│  (中心)          │ OTLP │  (Jaeger/     │
└──────────────┘      └─────────────────┘      └─────────────────┘      └──────────────┘
                        exporter: otelarrow      receiver: otelarrow
                        两个 Collector 之间用 Arrow 列式协议传输，
                        网络带宽显著降低
```

> 💡 **译注**：典型部署是在两跳 Collector 之间启用 Arrow 协议。应用 SDK 仍发标准 OTLP，边缘 Collector 接收后通过 otelarrow exporter 发送，中心 Collector 用 otelarrow receiver 接收后再转成 OTLP 发往后端。

我们非常重视用户，因此开发了验证框架以减少错误并降低回归风险。我们使用遥测数据生成器测试编码和解码过程，特别是 OTLP 与 OpenTelemetry Protocol with Apache Arrow 之间的相互转换。此外，还部署了一个灵活的比较器，用于在语义上比较生成器产生的原始 OTLP 请求与编码/解码后得到的 OTLP 请求。这种方法使我们能够处理大量边界情况并修复若干关键 bug。为了精确定位潜在问题的根源，我们的评估在两个不同层面进行：首先是基础层面，我们直接与核心编码/解码机制交互，绕过 collector 集成和网络通信；其次是 collector 层面，对整个流水线进行全面审查，包括网络交互。

为了加强解码方法对畸形（无论是否有意）的 OpenTelemetry Protocol with Apache Arrow 消息的抵御能力，我们在解码前故意向消息中引入异常。我们的目标是确保解码方法在遇到无效输入时返回错误消息，而不是崩溃。

除了这些自动化程序外，ServiceNow Cloud Observability 还进一步在多个 staging 环境中部署了实验性 collector。这是为了评估 collector 的行为以及协议在面对真实流量时的韧性。这些部署不仅改进了我们的自动化验证框架，还验证了我们的基准测试结果。

虽然我们已努力识别和解决回归与问题，但我们认识到真实场景的复杂性和多样性。因此，我们鼓励社区在各种部署场景和流量负载下评估这种新协议，从最不敏感的环境开始。你的部署和反馈将帮助我们进一步加强这个项目。

为方便这个测试阶段，我们还改进了 file exporter，以压缩格式保存和匿名化数据。我们开发了工具来分析和重放这些匿名化流量，以识别 bug 或低效来源。这种方法最近在改进为给定流量定义最佳 Arrow schema 的逻辑方面发挥了重要作用。在一次生产环境实验中，我们注意到在处理 100 万个 span 后压缩率出现下降。经过分析，我们能够定位问题根源并调整协议，确保不再出现此类退化（见此 [PR](https://github.com/open-telemetry/otel-arrow/pull/82)）。

## 下一步

未来，我们计划专注于在整个生态系统中全面集成 OpenTelemetry Protocol with Apache Arrow。拟议的开发如下（不一定按优先级排序）：

- **开发原生支持 OpenTelemetry Protocol with Apache Arrow 和多变量指标的 Schema-First 客户端 SDK 生成器**：面向高遥测产出场景的优化。
- **在 Collector 中引入新的流水线类型**：这将引入新一代专门为消费和/或生产 OpenTelemetry Protocol with Apache Arrow 消息而设计的 receiver、processor 和 exporter。通过简化组件间通信，我们预计将提升数据处理效率。由于绕过了与 OTLP 之间的转换以及遥测批次的序列化和反序列化，预期会有显著加速。
- **利用 Apache Arrow 生态系统中基于 SIMD 的数据处理引擎**：这将进一步加速遥测数据处理并扩展数据处理能力的范围。
- **考虑添加 Parquet exporter**：这得益于 Apache Arrow 与 [Apache Parquet](https://parquet.apache.org/) 之间现有的桥接。
- 预期更广泛的社区还将开发更精简的 exporter，以更好地与特定遥测后端集成。

![OTel Collector](<https://opentelemetry.io/blog/2023/otel-arrow/otel-arrow-collector.png)

## 结论

我们很高兴看到社区测试和基准测试这一新协议。在我们看来，这代表了 OpenTelemetry 社区的一个重要里程碑，更令人兴奋的发展还在前方。

对于希望深入了解 OpenTelemetry 与 Apache Arrow 集成细节的人，我们推荐阅读 Apache Arrow Blog 上的这两篇文章：[[1](https://arrow.apache.org/blog/2023/04/11/our-journey-at-f5-with-apache-arrow-part-1/)、[2](https://arrow.apache.org/blog/2023/06/26/our-journey-at-f5-with-apache-arrow-part-2/)]。你会看到关于如何有效表示 OTel metrics、logs 和 traces 这些层次化和动态对象的各种方法的介绍。

我们要感谢我们的雇主 F5 和 ServiceNow Cloud Observability，允许我们主导并执行这个项目。此外，我们还要感谢众多 OTel 技术领导者的宝贵帮助。

## 链接

- OpenTelemetry Protocol with Apache Arrow 规范 -
  [OTEP 0156](https://github.com/open-telemetry/opentelemetry-specification/blob/5239912e97a4df50b206f5fa8241dd6cd8d2dbf8/oteps/0156-columnar-encoding.md?from_branch=main)
- OpenTelemetry Protocol with Apache Arrow（编码器/解码器）
  [仓库](https://github.com/open-telemetry/otel-arrow)。
- Receiver
  [文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/8087a16245f48f5648994e02fa6d0659d55dfafb/receiver/otelarrowreceiver/README.md?from_branch=main)。
- Exporter
  [文档](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/f4661d486acbbef5c4fb071adafe5818035d2512/exporter/otelarrowexporter/README.md?from_branch=main)。

---

## 总结

**关键结论**

- 该协议在压缩后可将遥测数据流量减少 10 倍，相比启用 Zstandard (zstd) 压缩的现有 OTLP 协议提升 40% 的压缩效率，特别适合通过互联网传输大量遥测数据
- 该协议设计为 OTLP 的补充方案，专门针对大规模遥测数据场景
- 小批次（10 spans）：提升 10-20%

**行文脉络**

- 为什么需要新协议？
- 如何在我的部署中使用 OpenTelemetry Protocol with Apache Arrow？
- 下一步
- 结论
- 链接

*（本段由正文结构与核心要点自动整理。）*
