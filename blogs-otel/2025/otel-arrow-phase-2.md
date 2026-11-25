# OpenTelemetry Protocol with Apache Arrow —— 第二阶段公告

> 原文标题：OpenTelemetry Protocol with Apache Arrow - Phase 2 Announcement
> 原文链接：<https://opentelemetry.io/blog/2025/otel-arrow-phase-2/>
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 宣布 OTel-Arrow 项目进入第二阶段
- 目标是研究 Rust 管道的性能，以及如何成功地与 Collector 的 Golang 生态系统集成
- 核心假设是：如果从 SDK 开始到管道结束全程使用零拷贝、列式导向范式会发生什么？

## 导读

我们很高兴地宣布 OpenTelemetry Protocol with Apache Arrow 项目（OTel-Arrow）的下一个阶段。我们在数年前启动了该项目，目标是打通 OpenTelemetry 数据与 Apache Arrow 生态系统之间的桥梁。Apache Arrow 是一个为面向列的数据生产者和消费者之间零拷贝交换结构化数据而设计的框架。（全文分 1 个小节展开。）

---

我们相信，通过 Apache Arrow 让 OpenTelemetry 数据可被外部系统访问，将带来强大的集成能力，并有可能催生新的遥测系统和应用。对于大量遥测数据流，我们知道面向列的数据处理方式效率显著更高，具有更好的数据压缩和性能。

我们选择用 Rust 来探索这一阶段的项目。在 OpenTelemetry 治理委员会的帮助下，我们定义了项目范围，包括研究基于 Rust 的 OpenTelemetry 管道的潜力——而无需"成为"一个 Collector。我们将研究 Rust 管道的性能，以及如何将我们的工作与 OpenTelemetry Collector 基于 Golang 的生态系统成功集成。

本项目旨在验证我们最初的假设。我们正在研究：如果从端到端——从 SDK 开始并在整个管道中延续——使用零拷贝、面向列的范式，会发生什么以及什么是可能的。

我们不禁注意到：Apache Arrow 周围的 Rust 生态系统庞大而活跃，我们认为不探索这一领域将错失良机。我们特别有兴趣将 Apache DataFusion 库与 OpenTelemetry 管道连接起来，我们相信 OpenTelemetry 用户将从与其数据湖更直接的集成中受益。

我们有动力用 Rust 构建端到端的 OTAP 管道，遥测数据在产生时即被放入 Arrow record batch。OTel-Arrow 项目期望在探索这一机遇时与 OpenTelemetry-Rust SDK 紧密协作。我们有兴趣让 OTAP 管道安全地可嵌入，通过对内存的严格控制和对 thread-per-core 运行时的支持。

> 💡 **译注**：Apache Arrow 是一种内存中的列式数据格式，支持零拷贝数据传输，避免了序列化/反序列化开销。面向列的格式在处理大规模遥测数据时具有更高的压缩率和处理效率，因为同类数据连续存储，更适合现代 CPU 缓存和向量化计算。

在项目的第一阶段，我们通过 Golang 适配器库以及 OpenTelemetry Collector Contrib 仓库中匹配的 Exporter 和 Receiver 组件开发了该协议。我们将继续维护这些组件，确保 Go 和 Rust 管道之间没有障碍，并将持续履行这一承诺。我们将确保 OTAP 管道可以从 OpenTelemetry Collector 中执行。我们也希望让用 Rust 编写的 OTAP 管道能够访问 Golang Collector 组件。

为启动项目第二阶段，F5 的 [Laurent Quérel](https://github.com/lquerel) 贡献了其最初 OTel-Arrow 原型背后的工作——一个
[基于 Rust 的管道框架](https://github.com/open-telemetry/otel-arrow/pull/293)，
以 OpenTelemetry Collector 为模型。Greptime 的 [Lei Huang](https://github.com/v0y4g3r) 贡献了
[将 metrics 信号从 OTAP 转换为 OTLP 的 Rust 实现](https://github.com/open-telemetry/otel-arrow/pull/303)。

## 了解更多

新成立的 OTel-Arrow SIG 在 OpenTelemetry 日历上有一个
[会议时段](https://github.com/open-telemetry/community/?tab=readme-ov-file#implementation-sigs)。
期待你的参与！

```
   OTel SDK                OTAP 管道 (Rust)                    后端
   ┌──────────┐            ┌──────────────────────┐            ┌──────────┐
   │  产生    │  Arrow     │  零拷贝列式处理      │  OTLP /    │  数据湖  │
   │  遥测数据 │───────────▶│  DataFusion 集成     │───────────▶│  可观测  │
   │          │  Record    │  管道组件复用        │  Arrow     │  平台    │
   └──────────┘  Batches   └──────────────────────┘            └──────────┘
```

---

## 总结

**关键结论**

- OpenTelemetry 宣布 OTel-Arrow 项目进入第二阶段
- 目标是研究 Rust 管道的性能，以及如何成功地与 Collector 的 Golang 生态系统集成
- 核心假设是：如果从 SDK 开始到管道结束全程使用零拷贝、列式导向范式会发生什么？

**行文脉络**

- 了解更多

*（本段由正文结构与核心要点自动整理。）*
