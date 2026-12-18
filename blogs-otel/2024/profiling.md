# OpenTelemetry 宣布支持 Profiling

> 原文标题：OpenTelemetry announces support for profiling
> 原文链接：https://opentelemetry.io/blog/2024/profiling/
> 发布日期：文中未注明

---

## 核心要点

- OpenTelemetry 在实现 logs、metrics、traces 稳定化两年后，正式宣布支持 Profiling 信号
- 这是继 2022 年 KubeCon Europe 成立 Profiling SIG 以来的重大里程碑，标志着 OpenTelemetry 从"观测三大支柱"扩展到"全栈可观测性"
- Profiling 数据模型 OTEP 已合并，目标是在 2024 年实现稳定 spec 和实现

## 导读

2023 年，OpenTelemetry 宣布 [logs、metrics 和 traces](https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/) 实现稳定。虽然这是我们项目成立时的最初目标，但要实现为云原生应用提供内置可观测性的愿景，我们需要与社区一起持续演进。今年，我们很自豪地宣布，在 KubeCon + CloudNativeCon Europe 2022 瓦伦西亚站成立 Profiling SIG 恰好两年后，我们朝着这一目标迈出了一大步：合并了一个 profiling 数据模型 OTEP，并朝着今年实现稳定规范和实现迈进！（全文分 3 个小节展开。）

---

2023 年，OpenTelemetry 宣布
[logs、metrics 和 traces](https://www.cncf.io/blog/2023/11/07/opentelemetry-at-kubecon-cloudnativecon-north-america-2023-update/)
实现稳定。虽然这是我们项目成立时的最初目标，但要实现为云原生应用提供内置可观测性的愿景，我们需要与社区一起持续演进。今年，我们很自豪地宣布，在 KubeCon + CloudNativeCon Europe 2022 瓦伦西亚站成立 Profiling SIG 恰好两年后，我们朝着这一目标迈出了一大步：合并了一个 profiling 数据模型 OTEP，并朝着今年实现稳定规范和实现迈进！

OpenTelemetry profiling 信号的这一里程碑，反映了 profiling SIG 内部的协作努力，来自各种 profiling 厂商和终端用户的专注投入起到了关键作用。这包括以下社区成员的重要贡献：

- Felix Geisendörfer（Datadog）
- Alexey Alexandrov（Google）
- Dmitry Filimonov（Grafana Labs）
- Ryan Perry（Grafana Labs）
- Jonathan Halliday（Red Hat）

SIG 的集体努力聚焦于为 profiling 对齐最合适的数据格式，社区内活跃的讨论和提案就是明证。

在此之前已达成的一些里程碑包括：

- 建立
  [profiling 愿景对齐](https://github.com/open-telemetry/oteps/pull/212)
  （2022 年 8 月）
- 提出
  [v1 profiling 数据模型](https://github.com/open-telemetry/oteps/pull/237)
  （2023 年 9 月）
- 提出
  [v2 profiling 数据模型](https://github.com/open-telemetry/oteps/pull/239)
  （2023 年 11 月）

这些都在塑造 OpenTelemetry profiling 能力的方向和演进中发挥了关键作用。这些社区主导的讨论和贡献彰显了项目对包容性和协作的承诺，确保利用广泛的洞察和专业知识来推动 OpenTelemetry 的开发。

## 什么是 profiling？

Profiling 是一种在运行时动态检查应用代码行为和性能的方法。持续 profiling 提供代码级的资源利用洞察，并允许这些 profiling 数据随时间推移、跨不同属性进行存储、查询和分析。它对开发者和性能工程师了解代码中究竟发生了什么是一项重要技术。OpenTelemetry 的
[profiling 信号](https://github.com/open-telemetry/opentelemetry-specification/blob/97c826b70e2f89cfdf655d5150791f3f0c2bae19/oteps/profiles/0239-profiles-data-model.md?from_branch=main)
扩展了这一领域已有的工作，并在行业内首次将 profiles 与来自应用和基础设施的其他遥测信号连接起来。这使得开发者和运维人员能够把跨服务的资源耗尽或糟糕用户体验，不仅关联到受影响的具体服务或 pod，还能关联到最负责的函数或代码行。

我们很高兴看到业界拥抱这一愿景，许多组织共同帮助定义 profiling 信号。更具体地说，以下两项捐赠正在进行中：

- Elastic 已
  [承诺捐赠](https://github.com/open-telemetry/community/issues/1918)
  其专有的基于 eBPF 的 profiling agent [^1]
- Splunk 已开始
  [捐赠其基于 .NET 的 profiler](https://github.com/open-telemetry/opentelemetry-dotnet-instrumentation/pull/3196)

这些捐赠给项目的目的是加速 OpenTelemetry profiling 的交付和实现。

> 💡 **译注**：Profiling 信号是 OTel 继 traces/metrics/logs 之后引入的第四种信号（Signal），用于采集程序运行时的调用栈采样数据；eBPF 是 Linux 内核技术，可在内核层高效采集 profiling 数据。

## 这对用户意味着什么？

Profiles 将支持自身与其他信号（如 logs、metrics 和 traces）之间的双向链接。你将能够轻松地从资源遥测跳转到对应的 profile。例如：

- 从 metrics 到 profiles：你将能够从 CPU 或内存使用的激增跳转到消耗该资源的确切代码片段
- 从 traces 到 profiles：你不仅将了解跨服务延迟的位置，当该延迟由代码某部分引起时，它还会反映在附加到 trace 或 span 的 profile 中
- 从 logs 到 profiles：日志通常提供"出了问题"的上下文，而 profiling 将允许你从仅仅追踪某事（例如 Out Of Memory 错误）跃升到看到具体哪些代码部分在耗尽内存资源

这些只是其中一部分，且这些链接也支持反向工作。更广泛地说，profiling 通过让用户以最少的额外代码/精力查询和理解应用的一个全新维度，帮助兑现可观测性的承诺。

## 运动中的社区

没有每天在 OpenTelemetry 上辛勤付出的贡献者，这项工作不可能完成。我们最近跨越了一个新里程碑：每月有超过 1000 名独立开发者贡献该项目，代表超过 180 家公司。在我们最受欢迎的仓库中，OpenTelemetry 每月有超过 3000 万次下载 [^2]，新的开源项目正以稳定的节奏采用我们的标准，包括
[Apache Kafka](https://cwiki.apache.org/confluence/display/KAFKA/KIP-714%3A+Client+metrics+and+observability)，
以及[更多](https://opentelemetry.io/ecosystem/integrations)。我们也在深化与 CNCF 内外其他开源项目的集成，例如
[OpenFeature](https://openfeature.dev)
和
[OpenSearch](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/23611)，
此外还有我们与 Kubernetes、Thanos、Knative 等的现有集成。

在我们继续实现和稳定化现有 tracing、metrics 和 log 信号，同时添加对 profiling、客户端 RUM 等支持之际，2024 年有望成为 OpenTelemetry 又一个大年。现在正是参与的好时机！要了解更多，请查看[网站](/)的其余部分。

[^1]: 待 OpenTelemetry 维护者完成尽职调查和审查。

[^2]: 根据我们的 .NET、Java 和 Python API 的公开下载统计。

---

## 总结

**关键结论**

- OpenTelemetry 在实现 logs、metrics、traces 稳定化两年后，正式宣布支持 Profiling 信号
- 这是继 2022 年 KubeCon Europe 成立 Profiling SIG 以来的重大里程碑，标志着 OpenTelemetry 从"观测三大支柱"扩展到"全栈可观测性"
- Profiling 数据模型 OTEP 已合并，目标是在 2024 年实现稳定 spec 和实现

**行文脉络**

- 什么是 profiling？
- 这对用户意味着什么？
- 运动中的社区

*（本段由正文结构与核心要点自动整理。）*
