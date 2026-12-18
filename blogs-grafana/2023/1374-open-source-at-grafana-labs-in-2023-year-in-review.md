# Grafana Labs 2023 年的开源：年度回顾

> 原文标题：Open source at Grafana Labs in 2023: Year in review
> 原文链接：https://grafana.com/blog/open-source-at-grafana-labs-in-2023-year-in-review/
> 发布日期：2023-12-22

---


## 核心要点

- 利用 Prometheus TSDB 的结构来避免部分倒排索引查找，并在某些集群把 store-gateway 的内存用量最多降低 64%
- 而今天，活跃的 Loki 集群已超过 10 万个
- 随着 Grafana 10 发布，这个 OSS 项目显著演进，提供了更直观的用户体验、更健壮的安全与认证能力，当然还有创新的新方式来可视化数据并从中提取价值
- 8 月发布的 Grafana Pyroscope 1.0 为开发者提供了对其代码资源使用情况更深的可见性 —— 反过来这又帮助他们更好地理解应用性能并优化成本
- 一次大版本发布、一个十周年、一部记录其崛起的纪录片 —— 2023 年 Grafana 有很多重大时刻

## 导读

在 Grafana Labs，开源始终是我们 DNA 的一部分。但在 2023 年 —— 这一年我们回顾了 Grafana 的十年，还有诸多其他重大 OSS 里程碑 —— 我们开源社区的力量显得尤为真切可感。（全文分 3 个小节展开。）

---

「Grafana 的成功真正是由每一个加入我们使命的人所驱动的 —— 不只是 Grafana Labs 团队，还有更广泛的社区。」Grafana Labs 联合创始人 Anthony Woods 在 6 月的 [GrafanaCON 2023 主题演讲](https://grafana.com/about/events/grafanacon/2023/session/keynote-grafana-10/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)中说，「你们当过我们的老师、我们的测试员、我们的排障帮手，当然，还有我们的拼写检查器。我对未来非常兴奋。Grafana 才刚开始。」

Woods 的这番话就出现在 Grafana 10 揭幕之前 —— 它是这款开源可视化软件的最新大版本，在过去十年里已成长为全球拥有 2,000 多万用户的产品。（顺便一提，想进一步了解 Grafana 的起源故事以及我们的 OSS 社区如何演进？看看我们的新纪录片[《The Story of Grafana》](https://grafana.com/blog/2023/12/12/the-story-of-grafana-documentary-the-community-behind-the-code/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)。）

从 LGTM Stack 的重大更新，到 Grafana Pyroscope 与 Grafana Beyla 等新 OSS 项目的推出，2023 年对 Grafana Labs 的开源软件与 OSS 社区来说是重磅的一年。

以下是部分亮点。

## Grafana LGTM Stack 更新

### Grafana Loki

今年，[Grafana Loki](https://github.com/grafana/loki) —— 受 Prometheus 启发、水平可扩展、高可用的多租户日志聚合系统 —— [庆祝了它的五周年](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)。确实有很多值得庆祝的东西。

%3Aquality(90)%2F&w=3840&q=75)

9 月，[Grafana Loki GitHub 仓库](https://github.com/grafana/loki)突破了 20,000 颗星 —— 这一成就凸显了该开源项目背后的势头。而今天，活跃的 Loki 集群已超过 10 万个。

这一年 Loki 还做了若干重大更新，包括：

- 通过 structured metadata [增强日志摄取与 OpenTelemetry 支持](https://grafana.com/blog/2023/12/11/open-source-log-monitoring-the-concise-guide-to-grafana-loki/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text#better-log-ingestion-and-opentelemetry-support)。
- 随着 [Loki 2.8 发布](https://grafana.com/blog/2023/04/06/grafana-loki-2.8-release-tsdb-ga-logql-enhancements-and-a-third-target-for-scalable-mode/?pg=blog&plcmt=body-txt)，我们的新 TSDB 索引正式进入 General Availability。Loki 的 TSDB 索引直接受 Prometheus TSDB 存储格式启发，提供了更好的资源利用率与更高效的查询。
- 若干 [LogQL 增强](https://grafana.com/blog/2023/09/07/grafana-loki-2.9-release-tsdb-volume-endpoints-remote-rule-evaluations-logql-optimizations/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)，加速行解析与正则解析。

*更多信息请查看我们* *[最近的 Loki 博客文章](https://grafana.com/tags/loki/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)* *与* *[Loki 文档](https://grafana.com/docs/loki/latest/?pg=blog&plcmt=body-txt)**。*

### Grafana

一次大版本发布、一个十周年、一部记录其崛起的纪录片 —— 2023 年 Grafana 有很多重大时刻。

随着 [Grafana 10](https://grafana.com/blog/2023/06/13/grafana-10-release-all-the-new-features-to-know/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text) 发布，这个 OSS 项目显著演进，提供了更直观的用户体验、更健壮的安全与认证能力，当然还有创新的新方式来可视化数据并从中提取价值。一些值得注意的 Grafana 10 更新包括：

- **Grafana Scenes**：一个新的前端库，让 Grafana 插件开发者可以把动态的、类 dashboard 的体验直接构建进自己的应用插件。
- **Grafana public dashboards**：把 dashboard 分享给组织外的任何人，并允许用户折叠行、隐藏查询、放大 panel。
- **更多数据可视化选项**：新的 [trend panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/trend/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)用于绘制递增数值 X 轴的数据，以及新的 [datagrid panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/datagrid/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text) —— 它通过类电子表格的界面简化数据管理。
- **Grafana subfolders**：新特性，允许你按业务单元、团队或任何你偏好的结构把 dashboard 组织进文件夹。
- **SAML 认证**：新的引导式设置体验，简化 SAML 配置流程。

%3Aquality(90)%2F&w=3840&q=75)

这些 Grafana 10 新特性（以及更多特性）令人兴奋还有另一个原因：它们揭晓的时间点，正好是社区庆祝并回顾这款开源可视化工具十年历程的时刻。

正如 Grafana Labs 联合创始人兼 CEO Raj Dutt 在 GrafanaCON 2023 主题演讲中所说：「很难相信 Torkel [Ödegaard] 发布 Grafana 已经十年了 —— 从一个小个子、一个大梦想，成长为世界上最受欢迎的数据可视化软件。」

*想了解更多，请读我们* *[最新的 Grafana 博客文章](https://grafana.com/tags/grafana/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)* *与* *[Grafana 文档](https://grafana.com/docs/grafana/latest/?pg=blog&plcmt=body-txt)**。*

### Grafana Tempo

今年，OSS 社区也迎来了 Grafana Tempo 的最新大版本发布 —— 这款开源、易用、高可扩展的分布式追踪后端。

[Tempo 2.0](https://grafana.com/blog/2023/02/01/new-in-grafana-tempo-2.0-apache-parquet-as-the-default-storage-format-support-for-traceql/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text) 引入了两个重要的新特性：

- **支持 TraceQL**：受 PromQL 与 LogQL 启发，[TraceQL](https://grafana.com/docs/tempo/latest/traceql/?pg=blog&plcmt=body-txt) 是一门专为发现 trace 而设计的新查询语言。有了 TraceQL，Tempo 用户能比以往更轻松、更快速地找到他们想要的那条 trace。
- **[Apache Parquet](https://parquet.apache.org/) trace 存储后端**：作为 Tempo 的新默认后端，Apache Parquet 以完全开放的格式存储 trace 数据，让用户能够接入支持 Parquet 的庞大数据库与查询引擎生态。

Tempo 全年还有若干其他增量版本，包括 [2.1](https://grafana.com/blog/2023/05/02/grafana-tempo-2.1-release-traceql-performance-improvements/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)、[2.2](https://grafana.com/blog/2023/08/02/grafana-tempo-2.2-release-traceql-structural-operators-are-here/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)与 [2.3](https://grafana.com/blog/2023/11/01/grafana-tempo-2.3-release-faster-trace-queries-traceql-upgrades/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)，它们让这些新特性更强大、更高效。

%3Aquality(90)%2F&w=3840&q=75)

*想了解 Tempo 的最新更新，请读我们近期的* *[Grafana Tempo 博客文章](https://grafana.com/tags/tempo/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)* *与* *[Tempo 文档](https://grafana.com/docs/tempo/latest/?pg=blog&plcmt=body-txt)**。*

### Grafana Mimir

自[推出 Mimir](https://grafana.com/blog/2022/03/30/announcing-grafana-mimir/?pg=blog&plcmt=body-txt) —— 这款开源、高可用、多租户、用于长期存储的 TSDB —— 以来，我们做了许多增强，以[提升规模](https://grafana.com/blog/2022/04/08/how-we-scaled-our-new-prometheus-tsdb-grafana-mimir-to-1-billion-active-series/?pg=blog&plcmt=body-txt)、让[上手](https://grafana.com/docs/mimir/latest/get-started/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)更容易，并[提升查询性能](https://grafana.com/blog/2022/07/20/how-we-improved-grafana-mimir-query-performance-by-up-to-10x/?pg=blog&plcmt=body-txt)。2023 年，我们继续拓展边界，让 Mimir 成为世界上最具可扩展性与性能最好的开源时间序列数据库。

Mimir 的一些最新更新包括：

- [一系列改进](https://grafana.com/blog/2023/07/06/breaking-the-memory-barrier-how-grafana-mimirs-store-gateway-overcame-out-of-memory-errors/?pg=blog&plcmt=body-txt#what-is-the-store-gateway)，让 Mimir 能以有界内存利用率运行任何查询。
- 利用 Prometheus TSDB 的结构来[避免部分倒排索引查找](https://grafana.com/blog/2023/08/21/less-is-more-how-grafana-mimir-queries-run-faster-and-more-cost-efficiently-with-fewer-indexes/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)，并在某些集群把 store-gateway 的内存用量最多降低 64%。
- [从 store-gateway 中去掉 mmap](https://grafana.com/blog/2023/07/17/improving-query-performance-in-grafana-mimir-why-we-dropped-mmap-from-the-store-gateway/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text#the-solution-bye-mmap)，进一步提升查询性能。
- 新增用于跟踪 active series 中 native histogram 的指标。

Mimir 在 GitHub 上大约有 [3,000 颗星](https://star-history.com/#grafana/mimir&Date)（还在增长），人气持续上升 —— 我们迫不及待想看未来会怎样。

*想进一步了解 Grafana Mimir，请观看我们的免费网络研讨会「**[Intro to Grafana Mimir: The open source time series database that scales to 1 billion metrics & beyond](https://grafana.com/go/webinar/intro-to-grafana-mimir/?pg=blog&plcmt=body-txt)**」，以及我们的* *[Grafana Mimir 文档](https://grafana.com/docs/mimir/latest/?pg=blog&plcmt=body-txt)**。*

> ### 用 Grafana Champions 计划庆祝我们的 OSS 社区
>
> 今年 Grafana Labs 开源社区的另一个里程碑，是 Grafana Champions 计划的启动。
>
> 这个[于 8 月推出的新计划](https://grafana.com/blog/2023/08/17/introducing-the-grafana-champions-program-celebrating-our-open-source-community/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)旨在认可 Grafana 社区内的专家、放大他们的贡献，并帮助他们与 Grafana Labs 团队建立协作伙伴关系。
>
> Grafana Champions 承担着各种角色、履行着各种职能，但他们都有回馈社区并帮助他人的习惯 —— 无论是写一篇博客、在会议上演讲，还是贡献代码。
>
> 看看我们的 [Champions 页面](https://grafana.com/community/champions/?pg=blog&plcmt=body-txt)，了解目前在计划中的 Grafana 专家。如果你有兴趣加入，我们鼓励你[今天就申请](https://go2.grafana.com/grafanachampions.html?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)！

## 更多开源项目

除 LGTM Stack 之外，今年我们还对若干其他 OSS 项目做了一系列更新，包括 [Grafana k6](https://grafana.com/blog/2023/12/14/new-in-grafana-k6-the-latest-oss-features-in-v0.48.0-and-user-defined-project-limits-in-grafana-cloud-k6/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)（我们的负载测试与可靠性工具）、[Grafana Agent](https://grafana.com/blog/2023/11/29/grafana-agent-v0.38-release-new-opentelemetry-components-configuration-improvements-and-more/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)（我们的厂商中立遥测采集器）、[Grafana Faro](https://grafana.com/blog/2023/02/10/watch-how-to-pair-grafana-faro-and-grafana-k6-for-frontend-observability/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)（我们高度可配置的、用于真实用户监控 RUM 的 Web SDK）以及 [Grafana OnCall](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)（我们的 on-call 管理系统）。

我们还推出了两个新的开源项目：Grafana Pyroscope 与 Grafana Beyla。

### Grafana Pyroscope

把 Grafana Phlare（我们在 2022 年发布的开源持续剖析工具）与我们[收购 Pyroscope](https://grafana.com/blog/2023/03/15/pyroscope-grafana-phlare-join-for-oss-continuous-profiling/?pg=blog&plcmt=body-txt)所获得的能力强大的持续剖析技术结合起来，会得到什么？答案是 Grafana Pyroscope —— 一个高效且高可扩展的开源剖析数据库。

8 月发布的 [Grafana Pyroscope 1.0](https://grafana.com/blog/2023/08/29/grafana-pyroscope-1.0-release-continuous-profiling/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text) 为开发者提供了对其代码资源使用情况更深的可见性 —— 反过来这又帮助他们更好地理解应用性能并优化成本。以下是几个需要了解的重要特性：

- **水平可扩展**：你可以在多台机器上运行 Grafana Pyroscope，轻松扩展数据库以应对剖析数据量。
- **高可用**：Grafana Pyroscope 会复制传入的 profile，降低数据丢失风险 —— 即使发生故障也是如此。
- **成本高效的 profile 存储**：Grafana Pyroscope 使用对象存储做长期数据存储，有助于降低成本。
- **原生多租户**：你可以隔离数据与查询，让不同团队或业务单元共用同一个数据库。

%3Aquality(90)%2F&w=3840&q=75)

*请查看我们的* *[Pyroscope 文档](https://grafana.com/docs/pyroscope/latest/?pg=oss-pyroscope&plcmt=hero-btn-3)* *，以及 GrafanaCON 2023 的点播演讲「**[Continuous profiling with Grafana Pyroscope: developer experience, flame graphs, and more](https://grafana.com/about/events/grafanacon/2023/session/continuous-profiling-with-grafana-pyroscope/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)**」了解更多。*

### Grafana Beyla

在 ObservabilityCON 2023 上，我们宣布 [Grafana Beyla 1.0](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text) 正式可用。

Grafana Beyla 是一款面向 OpenTelemetry 与 Prometheus 应用的开源 eBPF 自动插桩工具。它帮助你快速开始对 Go、C/C++、Rust、Python、Ruby、Java、NodeJS、.NET 等等应用做应用可观测性。随着 Beyla 1.0 的发布，我们还推出了两个不在 [Beyla public preview](https://grafana.com/blog/2023/09/13/grafana-beyla-open-source-ebpf-auto-instrumentation/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)中存在的新特性：

- **多进程支持**：在 Grafana Beyla 的 public preview 中，你需要为每个被插桩的应用部署一个独立的 Beyla 实例作为「sidecar」，这有时会导致不必要的资源消耗。Beyla 1.0 的多进程支持解决了这个问题：你现在可以把单个 Beyla 实例配置为监控多种应用。
- **启发式 HTTP 路径装饰器**：这个新的 route 装饰器会自动把高基数 URL 路径转换为低基数 route 以降低成本 —— 无需大量配置。

其他 Beyla 改进已经在我们的规划中，包括分布式追踪，以及监控 HTTP 与 gRPC 之外更多协议的能力。

*更多信息请参考我们的* *[Beyla 文档](https://grafana.com/docs/grafana-cloud/monitor-applications/beyla/?pg=oss-beyla&plcmt=hero-btn-1)**。*

## OpenTelemetry 与 Prometheus

Grafana Labs 一直是 [OpenTelemetry](https://opentelemetry.io/) 与 [Prometheus](https://prometheus.io/) 社区的活跃成员。事实上，我们是唯一一家同时在这两个开源项目贡献上处于领先的公司。

自 [Grafana Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt) 诞生起，我们就一直支持把 OTLP 作为主要输入协议，而 [Grafana Agent](https://grafana.com/docs/agent/latest/?pg=blog&plcmt=body-txt) 内嵌了部分 [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/)。我们持续加大对 OTel 开源项目的投入 —— 无论是把 OpenTelemetry 融入 Grafana Cloud 的 Application Observability 策略，还是在 [OTel Collector 中支持 Prometheus native histogram](https://github.com/open-telemetry/opentelemetry-collector-contrib/pull/17370)。OpenTelemetry 与 Prometheus 之间的互操作性也一直是我们关注的重点领域。

今年，我们为 Grafana Agent Flow [引入了新的 OpenTelemetry 组件](https://grafana.com/blog/2023/11/29/grafana-agent-v0.38-release-new-opentelemetry-components-configuration-improvements-and-more/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)。我们也在社区中保持活跃与参与：在 KubeCon + CloudNativeCon North America 2023 上，Grafana Labs 首席软件工程师 Juraci Paixão Kröhling 与其他 OpenTelemetry 项目维护者一起主持了一场 [OTel「Contribfest」](https://kccncna2023.sched.com/event/1R2rQ/contribfest-opentelemetry-contribfest-daniel-dyla-dynatrace-tyler-helmuth-honeycomb-juraci-paixao-krohling-grafana-labs-alex-boten-lightstep-anthony-mirabella-aws?iframe=no) —— 鼓励参会者为这个 OSS 项目修 bug、加新特性。同样在 KubeCon 上，Grafana Labs 工程总监 Ryan Perry [做了一场演讲](https://kccncna2023.sched.com/event/1R2mo/a-tale-of-two-flamegraphs-unlocking-performance-insights-in-a-diverse-application-landscape-ryan-perry-grafana-labs?iframe=no)，讲述我们在把持续剖析整合进 OpenTelemetry 方面的经验与努力。

我们期待在 Prometheus 与 OTel 两个社区中继续协作与创新。

*更多信息请查看我们的* *[OpenTelemetry](https://grafana.com/oss/opentelemetry/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)* *与* *[Prometheus](https://grafana.com/docs/grafana/latest/fundamentals/intro-to-prometheus/?pg=open-source-at-grafana-labs-in-2023-year-in-review&plcmt=in-text)* *文档。*

> 我们很想听听你的可观测性实践！请填写我们简短易答的[可观测性调查](https://docs.google.com/forms/d/12V2XC4QFaN5VjQ329BGJWCer1dJ8EqNONNmE8b48FAk/viewform?pg=blog&plcmt=button&edit_requested=true)。所有回答都将匿名，你还能帮助社区更好地理解可观测性的现状。

下图把 2023 年 OSS 项目的动作按「既有项目」与「新项目」两条线摊开：

```
  ┌─ 既有项目：LGTM Stack ────────────────────────────────────┐
  │  Loki  → 5 周年 / GitHub 20k stars / TSDB 索引 GA         │
  │          structured metadata（OTel 原生）/ LogQL 解析优化  │
  │  Grafana → 10.0（Scenes / public dashboards / datagrid）  │
  │            subfolders / SAML 引导式配置                    │
  │  Tempo → 2.0（Parquet 默认后端 + TraceQL）→ 2.1 → 2.2 → 2.3│
  │  Mimir → 有界内存查询 / 少查倒排索引 / 去掉 mmap           │
  └──────────────────────────────────────────────────────────┘

  ┌─ 既有项目：周边工具 ──────────────────────────────────────┐
  │  Grafana k6 v0.48.0 / Grafana Agent Flow 新 OTel 组件     │
  │  Grafana Faro（RUM SDK）/ Grafana OnCall                  │
  │  Grafana Champions 计划（8 月启动）                        │
  └──────────────────────────────────────────────────────────┘

  ┌─ 新项目 ─────────────────────────────────────────────────┐
  │  Grafana Pyroscope = Phlare + Pyroscope  → 1.0（8 月）     │
  │    水平扩展 / 高可用 / 对象存储 / 原生多租户               │
  │  Grafana Beyla 1.0（11 月）                                │
  │    eBPF 零代码插桩 / 多进程支持 / 启发式 route 装饰器       │
  └──────────────────────────────────────────────────────────┘

  ┌─ 上游社区 ───────────────────────────────────────────────┐
  │  OTel 与 Prometheus：唯一同时领先贡献两个项目的公司        │
  │  OTel Collector 支持 Prometheus native histogram          │
  │  KubeCon NA：OTel Contribfest / 持续剖析接入 OTel 的分享   │
  └──────────────────────────────────────────────────────────┘
```

可以看出，这一年的主要精力放在「把已有项目做大」和「把新收进来的项目整合成 1.0」这两件事上，而 OTel / Prometheus 的互操作性始终是横跨所有项目的底层线索。

> 💡 **译注**：文中多处出现 **GA（General Availability）** 与 **public preview** 的区分。GA 表示功能已正式可用、进入 SLA 与长期兼容承诺；public preview 表示开放试用但接口与行为仍可能变动。例如 Loki 的 structured metadata 在 2.9 中是 Experimental、3.0 才 GA，Beyla 的多进程支持则是从 public preview 到 1.0 才补齐的 —— 判断能否用于生产时，这个标签比版本号本身更关键。

---

## 总结

**关键结论**

- 利用 Prometheus TSDB 的结构来避免部分倒排索引查找，并在某些集群把 store-gateway 的内存用量最多降低 64%
- 而今天，活跃的 Loki 集群已超过 10 万个
- 随着 Grafana 10 发布，这个 OSS 项目显著演进，提供了更直观的用户体验、更健壮的安全与认证能力，当然还有创新的新方式来可视化数据并从中提取价值

**行文脉络**

- Grafana LGTM Stack 更新
- 更多开源项目
- OpenTelemetry 与 Prometheus

*（本段由正文结构与核心要点自动整理。）*
