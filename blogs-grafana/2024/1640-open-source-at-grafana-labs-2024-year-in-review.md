# Grafana Labs 的开源：2024 年度回顾

> 原文标题：Open source at Grafana Labs: 2024 year in review
> 原文链接：https://grafana.com/blog/open-source-at-grafana-labs-2024-year-in-review/
> 发布日期：2024-12-12

---


## 核心要点

- OTLP endpoint 支持。 通过实现原生转换，我们大幅提升了 OTLP 摄入性能——distributor 内存占用降低 30%、CPU 占用降低 8%
- 六年、超过 24,000 个 GitHub star，我们持续突破 Loki 能做什么的边界
- 更多 TraceQL 特性。 在 vParquet4 后端之上，我们新增了对事件（event）、span link 和数组的查询支持
- 根据最近的一份 OpenTelemetry 报告，2024 年它在 GitHub 上的代码提交量增长了 43%，在 Google 上的搜索量增长了 100%
- Alloy 在 GrafanaCon 2024上发布，沿用最早在 Grafana Agent Flow 中引入的组件、代码和概念

## 导读

开源一直是 Grafana Labs 所构建一切的基石，最早可以追溯到 Grafana 的创造者 Torkel Ödegaard [2013 年 12 月的第一次提交](https://grafana.com/story-of-grafana/?pg=blog&plcmt=body-txt)。（全文分 4 个小节展开。）

---

在 Grafana Labs 成立十年之后，开源在 2024 年依然是我们的驱动力，我们持续开发并演进核心 OSS 工具与技术。再加上我们对 OpenTelemetry 和 Prometheus 的贡献，以及 [Grafana Alloy](https://grafana.com/docs/alloy/latest/?pg=blog&plcmt=body-txt) 这类新的开源项目，这一切汇成了大量契合我们「大帐篷（big tent）」理念的开源成果。

「我们正在不同的可观测性方法之间架桥，向上游多个开源社区做贡献，并确保团队能用对的工具做对的事，」Grafana Labs CTO Tom Wilkie [最近表示](https://www.businesswire.com/news/home/20241105009431/en/Grafana-Labs-Strengthens-Cloud-Native-Ecosystem-with-Major-OpenTelemetry-and-Kubernetes-Monitoring-Updates)。「开源本该如此——包容、可互操作、专注于解决真实的用户需求。」

让我们看看 2024 年的一些最大亮点。

## Grafana LGTM Stack 更新

### Loki

随着 Grafana Loki 3.0 的发布，我们这个[日志聚合系统](https://grafana.com/docs/loki/latest/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)在 2024 年迎来一个重要里程碑。六年、超过 24,000 个 GitHub star，我们持续突破 Loki 能做什么的边界。

- **加速查询结果：** 3.0 版本引入了 Bloom filter，这是一个实验性功能，旨在更快返回「大海捞针」式查询。在与早期采用者合作、观察 Bloom filter 在规模化下的表现后，我们在 Loki 3.3 中调整了做法，[改为利用结构化元数据（structured metadata）](https://grafana.com/blog/2024/11/21/grafana-loki-3.3-release-faster-query-results-via-blooms-for-structured-metadata/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text#query-acceleration-via-bloom-filters)，使构建、下载和查询都更快。
- **原生 OpenTelemetry 支持。** 和 Loki Exporter 说再见吧！Loki 现在有了[原生 OTel 支持](https://grafana.com/blog/2024/04/09/grafana-loki-3.0-release-all-the-new-features/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text#native-opentelemetry-support)，从链路中去掉 Loki Exporter 后，摄入流水线更简单。查询体验也更好：你可以在查询时直接使用所有 OpenTelemetry 属性和日志事件元数据，无需任何反序列化。

### Grafana

即便已有十余年开发史、又完成了一次大版本发布，我们依然乐于寻找新方法改进 Grafana 的数据采集、关联与可视化。

从四月 GrafanaCON 2024 上[发布 Grafana 11.0](https://grafana.com/blog/2024/04/09/grafana-11-release-all-the-new-features/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)，到本月刚发布的 11.4，期间有大大小小大量升级。这里只列几项值得注意的。

- **自定义可视化。** Canvas panel 自 Grafana 9.x 引入以来人气持续上升，今年我们对其做了多项改进，包括呼声很高的流程图（flowcharting）特性。
- **更易规模化地管理。** 通过加入子文件夹（subfolder）、Azure Monitor 的用户级认证，以及针对大型 dashboard 的改进版 dashboard 转 PDF 功能，我们让大型组织更容易管理其环境、在各组织之间安全共享洞见。
- **Scenes 驱动的 dashboard。** Grafana dashboard 的架构[迁移到了 Scenes 库](https://grafana.com/blog/2024/10/31/grafana-dashboards-are-now-powered-by-scenes-big-changes-same-ui/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)，让你的 dashboard 更稳定、更动态、更灵活。
- **文本换行。** 你们要求的，我们很高兴交付了。我们为 [table panel](https://grafana.com/docs/grafana/latest/panels-visualizations/visualizations/table/?pg=blog&plcmt=body-txt)启用了单元格内文本换行，让冗长绕口的文本更易阅读。
- **Grafana Alerting 升级。** Grafana 11.x 的一大重点是帮你简化告警管理，从 [Keep last state](https://grafana.com/docs/grafana-cloud/whats-new/2024-03-15-keep-last-state-for-grafana-managed-alerting/?pg=blog&plcmt=body-txt) 到告警全景视图，再到告警模板。我们还为通知加了基于角色的访问控制，并推出了 [Grafana 托管的 recording rule](https://grafana.com/blog/2024/12/03/grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)。

### Tempo

Grafana Tempo——我们易用、高规模的分布式追踪后端——在 2024 年发布了三个小版本，带来了大量性能与功能改进。

- **TraceQL metrics。** 这是 Tempo 2.4 引入的实验性功能，[TraceQL metrics](https://grafana.com/docs/tempo/latest/operations/traceql-metrics/?pg=blog&plcmt=body-txt) 从 trace 生成指标，方式很像 LogQL 从日志生成指标。最初只支持 `rate()` 函数，Tempo 2.5 增加了 `quantile_over_time()` 和 `histogram_over_time()`，因此你也能对数值做聚合。
- **更多 TraceQL 特性。** [在 vParquet4 后端之上](https://grafana.com/blog/2024/09/05/grafana-tempo-2.6-release-performance-improvements-and-new-traceql-features/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text#traceql-features)，我们新增了对事件（event）、span link 和数组的查询支持。
- **更好的性能。** Tempo 2.6 为 TraceQL 带来了若干[性能改进](https://grafana.com/docs/tempo/latest/release-notes/v2-6/?pg=blog&plcmt=body-txt#traceql-improvements)，同时因轮询机制改进而显著降低了内存占用。
- **gRPC streaming。** Tempo 2.5 为大多数 Tempo HTTP endpoint 加上了 gRPC streaming 支持，包括 TraceQL 搜索、标签名查找、标签值查找和 TraceQL metrics。

### Mimir

Grafana Mimir 的四个 2.1x 小版本，让我们这个兼容 Prometheus 的长期存储时序数据库又前进了一步：

- **OTLP endpoint 支持。** 通过实现原生转换，我们大幅提升了 OTLP 摄入性能——[distributor](https://grafana.com/docs/mimir/latest/references/architecture/components/distributor/?pg=blog&plcmt=body-txt) 内存占用降低 30%、CPU 占用降低 8%。
- **PromQL engine。** 这个实验性功能（目前是 release candidate）降低了 Mimir querier 组件的内存峰值，这样针对数百万条时间序列的查询不再触发 OOM，用户也不必为 querier 过量配置资源。
- **基于 Kafka 的 ingest storage。** Kafka 这个开源分布式事件流系统是许多大型组织的关键工具。这个[实验性功能](https://grafana.com/docs/mimir/latest/configure/configuration-parameters/?pg=blog&plcmt=body-txt#ingest_storage)有助于管理与存储事件流相关的长期成本。
- **查询调度器路由优化。** 这项更新改善了查询执行的整体延迟，帮你更快拿到答案。

### 了解更多

你可以查阅我们的[文档](https://grafana.com/docs/?pg=blog&plcmt=body-txt)了解 Grafana LGTM Stack 的全部更新详情，以及其他 OSS 项目的宝贵升级，例如用于性能测试的 [Grafana k6](https://grafana.com/docs/k6/latest/?pg=blog&plcmt=body-txt)和用于持续 profiling 的 [Grafana Pyroscope](https://grafana.com/docs/pyroscope/latest/?pg=blog&plcmt=body-txt)。

> ### 不写查询也能做数据分析：Explore 应用
>
> Explore 应用套件[在 ObservabilityCon 2024 上发布](https://grafana.com/blog/2024/09/24/queryless-metrics-logs-traces-profiles/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)，提供一种有明确主张、直观、无需查询的用户体验，通过简单的点击交互，快速回答关于 metrics、logs、traces 和 profiles 的问题。这套应用面向所有用户——无论你不熟悉查询语言，还是只想简化找数据的过程的专家。
>
> Explore 应用在 Grafana OSS、Grafana Enterprise 和 Grafana Cloud 中均可用，包括 Explore Metrics、Explore Logs、Explore Traces 和 Explore Profiles。
>
> 看看[Explore 应用如何工作的演示](https://www.youtube.com/watch?v=YICcDk_ddC4)。
>
> **更新：** 自 2025 年 2 月 20 日起，*Explore 应用*（Explore Metrics、Explore Logs、Explore Traces、Explore Profiles）已更名为 *Drilldown 应用*（Metrics Drilldown、Logs Drilldown、Traces Drilldown、Profiles Drilldown）。

## 推出 Grafana Alloy

Grafana Labs 最新的开源项目 [Grafana Alloy](https://grafana.com/oss/alloy-opentelemetry-collector/?pg=blog&plcmt=body-txt)，是我们对 OpenTelemetry Collector 的发行版，内置 Prometheus pipeline，并支持 metrics、logs、traces 和 profiles。

Alloy 在 [GrafanaCon 2024](https://grafana.com/blog/2024/04/09/grafana-alloy-opentelemetry-collector-with-prometheus-pipelines/?pg=oss-alloy&plcmt=hero-btn-2)上发布，沿用最早在 Grafana Agent Flow 中引入的组件、代码和概念。此后我们推出了新特性，包括[实时调试（live debugging）](https://grafana.com/docs/alloy/v1.3/troubleshoot/debug/?pg=blog&plcmt=body-txt)，支持对数据流水线做实时监控，排障更高效。

> **注意：** Alloy 的前身 Grafana Agent 预计将于 2025 年 11 月 1 日进入 end-of-life 阶段。更多信息请阅读我们关于从 Grafana Agent 迁移到 Alloy 的 [FAQ 博客](https://grafana.com/blog/2024/04/09/grafana-agent-to-grafana-alloy-opentelemetry-collector-faq/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)。

## OpenTelemetry

OpenTelemetry 是云原生领域增长最快的开源项目之一。根据[最近的一份 OpenTelemetry 报告](https://grafana.com/opentelemetry-report/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)，2024 年它在 GitHub 上的代码提交量增长了 43%，在 Google 上的搜索量增长了 100%。

Grafana Labs 持续活跃在 OpenTelemetry 社区，以推动创新与采用。例如六月，Grafana Labs 工程师发布了[新的开源代码](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/datadogreceiver/README.md)，让用户能把 Datadog 指标格式转换为原生 OTLP 格式。这些由 OpenTelemetry Datadog receiver 采集并转换的指标，可以发往任何兼容 OpenTelemetry 的指标系统——无论是 Prometheus、Grafana Mimir 还是别的后端数据库。该 receiver 被标记为实验性，同时以 Grafana Alloy 组件和 OpenTelemetry 组件的形式提供。

我们还努力确保自己的开源技术与工具能与 OpenTelemetry 无缝协作：

### OpenTelemetry + metrics

在 Grafana 中，Explore Metrics 让用户无需编写 PromQL 就能浏览和分析兼容 Prometheus 的指标，现在它已扩展为可自动处理 OpenTelemetry 指标，用户不必再为每个系统单独建查询。这种统一方式意味着，无论数据是 Prometheus 格式还是 OpenTelemetry 格式，用户都能通过同一个一致的界面访问并可视化更多类型的指标。这项工作体现了 Grafana Labs 更大的承诺：在改善 OpenTelemetry 与 Prometheus 之间兼容性的同时，无论用户用什么格式，都在他们所在的地方与之相遇。

### OpenTelemetry + profiles

今年，OpenTelemetry 社区在把 profiling 确立为 [OTel 核心 signal](https://opentelemetry.io/blog/2024/profiling/)方面迈出了重要步伐。为与这些努力对齐，我们在上个月发布的 Grafana Pyroscope 1.10.0 中推出了对 OpenTelemetry profile 的实验性支持。

### OpenTelemetry + eBPF

2023 年 11 月，我们宣布 [Grafana Beyla 正式可用](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)——这是我们开源的、基于 OpenTelemetry 与 Prometheus 的 eBPF 自动插桩工具，帮你轻松上手应用可观测性。此后一年里，我们忙着壮大社区，让大家贡献重要补丁和其他改动，例如 [Beyla Helm chart](https://github.com/grafana/beyla/pull/642)。事实上，如今 Beyla 的外部贡献者与 Grafanista 的比例达到了 10:1。

自 1.0 版本（当时只跟踪 HTTP 与 gRPC 协议）以来，我们又加上了对 HTTP2、SQL、Redis 和 Kafka 的支持。我们还开始跟踪网络与连接指标，这让用户可以构建服务拓扑图（service graph）类的方案。

我们花了很大力气挑选合适的默认值，在易用性与「产生过多指标」之间取得平衡。所有这些工作的成果是，今年早些时候我们做到[用单个 Beyla daemonset 部署完成对整个 OpenTelemetry Demo 的插桩](https://grafana.com/events/observabilitycon/2024/opentelemetry-grafana-alloy-beyla-demo-of-instrumentation-ingestion/?pg=blog&plcmt=body-txt)。一个 Beyla 实例就为 [OpenTelemetry Demo](https://opentelemetry.io/ecosystem/demo/)中实现各服务所用的所有不同技术和协议生成了服务级应用指标，同时让那些未插桩的裸应用照常互相通信。

下图示意 Alloy 在 OSS 生态中的位置：

```
   应用（SDK 插桩）        无 SDK 的应用
        │                       │
        │ OTLP                  │ Beyla（eBPF 自动插桩）
        ▼                       ▼
   ┌──────────────────────────────────┐
   │         Grafana Alloy            │
   │  OTel Collector 发行版           │
   │  + 内置 Prometheus pipeline      │
   │  metrics · logs · traces ·       │
   │  profiles                        │
   └───────┬──────────┬───────┬───────┘
           ▼          ▼       ▼
       ┌──────┐  ┌──────┐ ┌───────┐
       │Mimir │  │ Loki │ │ Tempo │   长期存储
       └──────┘  └──────┘ └───────┘
           └──────────┴───────┘
                      ▼
                 ┌─────────┐
                 │ Grafana │
                 └─────────┘
```

## Prometheus 3.0

OpenTelemetry 与 Prometheus 是当今可观测性图景的两大基石。事实上，根据我们的 [2024 可观测性调查](https://grafana.com/observability-survey/2024/?pg=blog&plcmt=body-txt#intro)，绝大多数行业实践者都在投入 Prometheus（89%）或 OpenTelemetry（85%），近 40% 两者都在用。

Grafana Labs 深度投入这两个项目——也致力于让两者协同工作。为此，Grafana Labs 是 Prometheus 的第一大企业贡献者，也是 OpenTelemetry 的前十大贡献者。若干 Grafanista 还兼任 Prometheus maintainer，[协助支撑了 Prometheus 3.0 的发布](https://grafana.com/blog/2024/08/30/grafana-labs-at-promcon-prometheus-3.0-opentelemetry-native-histograms-and-more/?pg=open-source-at-grafana-labs-2024-year-in-review&plcmt=in-text)。

3.0 的发布是 Prometheus 支持 OpenTelemetry 的重要一步，也呼应了我们让最新项目 Beyla 和 Alloy 从一开始就同时支持两个生态的努力。

我们期待在新的一年里与开源社区开展更多合作！

> 💡 **译注**：这篇回顾里两条技术线特别值得关注。第一条是「去中间层」：Loki 3.0 的原生 OTel 支持让 Loki Exporter 这个独立组件彻底失业——数据从 Collector 直接以 OTLP 写进 Loki，属性在查询时才解析而非写入时反序列化。第二条是「格式互转」：Datadog receiver 把 Datadog 指标转成 OTLP，Mimir 的原生 OTLP 转换把 OTLP 转成内部格式，两条路方向相反但目标一致——让用户不必因为选了某个后端就被锁死在某个格式里。文中「10:1 的外部贡献者比例」也是个有意思的信号：一个项目是否真的在社区里扎根，看外部/内部贡献比往往比看 star 数更准。

*想了解 Grafana Cloud？[免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)* *即可获得永久免费层。*

---

## 总结

**关键结论**

- OTLP endpoint 支持。 通过实现原生转换，我们大幅提升了 OTLP 摄入性能——distributor 内存占用降低 30%、CPU 占用降低 8%
- 六年、超过 24,000 个 GitHub star，我们持续突破 Loki 能做什么的边界
- 更多 TraceQL 特性。 在 vParquet4 后端之上，我们新增了对事件（event）、span link 和数组的查询支持

**行文脉络**

- Grafana LGTM Stack 更新
- 推出 Grafana Alloy
- OpenTelemetry
- Prometheus 3.0

*（本段由正文结构与核心要点自动整理。）*
