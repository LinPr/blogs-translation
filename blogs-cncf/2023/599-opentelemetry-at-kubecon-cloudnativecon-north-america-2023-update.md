# OpenTelemetry 在 KubeCon + CloudNativeCon North America 2023 的进展更新

> 原文标题：OpenTelemetry at KubeCon + CloudNativeCon North America 2023 update
> 原文链接：https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/
> 发布日期：2023-11-07

---

## 核心要点

- **OpenTelemetry Logging 达到 General Availability**，已在多种语言中可用；随着 1.0 覆盖 traces、metrics、logging 三种信号，OTel 兑现了「统一云原生遥测框架」的承诺。
- **OTLP 达到 1.0**，成为稳定的传输基础；**Jaeger 已原生支持 OTLP**，**Prometheus 正在接入**的路上。
- 与 **Elastic** 合作对齐 **Elastic Common Schema** 与 OpenTelemetry **Semantic Conventions**，目标是一份完整的元数据规范。
- 下一年路线图聚焦两件事：**continuous profiling**（持续剖析）与**前端/客户端插桩**支持的扩展。
- 社区规模创纪录：仅 **2023 年 Q3** 就有接近 **2000 名**开发者贡献；贡献者来自 **200 多家**公司，**每月 1000 名**开发者参与。

## 导读

这是 OpenTelemetry 维护者在 KubeCon NA 2023 前后发布的一份年度进展速览，篇幅极短但信息密度高：三种信号里最后一块（Logging）已经 GA，OTLP 协议也到了 1.0，意味着「用一套 SDK、一个协议、一个 Collector 收全部遥测」这件事在 2023 年才真正意义上闭环。文章还交代了两条外部线索：与 Elastic 做 schema 对齐，以及把连续剖析和前端插桩列进下一年的路线图。读它的价值在于校准预期——哪些能力已经可以放心上生产，哪些还只是方向。这不是技术深度文，但它给出的版本号与时间点，是判断生态成熟度的可靠锚点。

---

对我们来说这是相当不平凡的一年，我们很想分享一些已经取得的进展。我想先感谢我们的贡献者和社区——你们的支持与贡献极其宝贵，我们一起达成了一些值得注意的里程碑。

## OpenTelemetry Logging 正式可用

好消息！OpenTelemetry Logging 现在已在多种语言中可用。随着 1.0 版本涵盖 traces、metrics 和 logging，我们已经兑现了提供一个统一的云原生遥测框架的承诺。

> 💡 **译注**：为什么 Logging GA 这件事的分量比它字面上更重？因为日志是三种信号里最难「标准化」的一个——trace 和 metric 有天然的结构（Span 树、时间序列），而日志长期是自由文本，各家 SDK 各写各的。OTel 的做法不是重新发明日志格式，而是定义日志的**数据模型 + 与 trace 的关联方式**（通过 trace_id / span_id 把一条日志挂到具体调用上）。只有这三者共用同一套 Resource 与 Context 语义，「从 metric 告警跳到 trace、再从 trace 定位到日志」的跳转才不需要手工拼字段。所以 Logging 1.0 是关联分析能力的地基。

## OpenTelemetry Protocol（OTLP）达到 1.0

这一年的另一个亮点是 OTLP 达到 1.0 版本。这巩固了它作为稳定基础的地位，我们也很高兴看到它在开源世界里被越来越广泛地采用。值得一提的是，Jaeger 已经原生集成了 OTLP，Prometheus 也正在朝同一方向推进。

## 与 Elastic 的合作

今年早些时候，我们与 Elastic 启动了一项协作，目标是把 Elastic Common Schema 与 OpenTelemetry 的 Semantic Conventions 对齐。这个仍在进行的项目有望交付一份完整的元数据规范，塑造云原生系统中结构化遥测数据的未来。

## 展望未来

我们下一年的路线图相当令人兴奋。我们的目标是在两个方向发力：引入**连续剖析（continuous profiling）**，以及把支持扩展到**前端/客户端插桩**。

## 社区亮点

要大声感谢我们不断壮大的社区！2023 年活跃贡献者数量出现了前所未有的增长。仅第三季度就有接近两千名开发者贡献，创下纪录。我们的贡献者群体现在来自 200 多家公司，每月有 1000 名开发者参与。从最终用户到主要云厂商，覆盖面既广又多元。此外，许多组织已经落地了 OpenTelemetry，并通过我们的 End-User Working Group 分享他们的经验。

感谢你参与这段旅程。为未来的更多创新与协作干杯！

---

## 总结

- 2023 年是 OTel 的**收敛之年**：Logging 补齐了最后一种信号，OTLP 到 1.0 稳定了传输层，两者合起来才让「统一框架」从口号变成可落地的架构。
- OTLP 1.0 的连带效应体现在生态侧：**Jaeger 原生支持**意味着追踪后端不必再靠专用 exporter，**Prometheus 的接入**则打通了指标侧原有的生态惯性——这是降低迁移门槛的关键一步。
- 与 Elastic 的 schema 对齐值得留意：ECS 与 SemConv 一旦收敛，日志与安全场景的字段命名就不再需要两套映射表，跨工具关联查询的成本会显著下降。
- 下一年两个方向的选择很有针对性：**continuous profiling** 补的是「第四种信号」，**前端/客户端插桩**补的是「遥测起点」——目前 OTel 的覆盖基本止于服务端进程，浏览器与移动端仍是空档。
- 社区数据提供了一个侧面判断：Q3 近 2000 名贡献者、200+ 家公司、每月 1000 人参与，说明这已经不是少数厂商主导的项目，选型时不必过度担心「单一供应商绑定」。
- 一句话概括：2023 年 OTel 把三种信号和传输协议都推到了 1.0，接下来要解决的是「从浏览器到内核」的覆盖广度问题。
