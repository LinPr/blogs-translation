# ObservabilityCON 2023：重大新闻发布、产品更新等等！

> 原文标题：ObservabilityCON 2023: Major news announcements, product releases, and more!
> 原文链接：https://grafana.com/blog/observabilitycon-2023-announcements/
> 发布日期：2023-11-15

---


## 核心要点

- 为帮用户更快上手应用可观测性，Grafana Labs 推出了开源项目 Grafana Beyla，随着 Grafana Beyla 1.0 发布现已 GA
- 在伦敦 ObservabilityCON 2023 的开幕主题演讲中，我们宣布了一系列新更新，让开源可观测性社区更容易、更快速地开始构建并扩展自己的可观测性栈
- 查看 ObservabilityCON 2023 开幕主题演讲中的全部公告，并订阅以获知所有 ObservabilityCON 议程何时可点播观看
- 该公司由 Manoj Acharya 于 2020 年创立，他是 AppDynamics 招聘的第五名工程师，从零构建了那个产品
- 对 SLO 的兴趣与需求持续增长 —— 根据 Grafana Labs 2023 可观测性调查，超过一半的受访者表示他们正在使用 SLO 或正朝这个方向推进

## 导读

在[伦敦 ObservabilityCON 2023](https://grafana.com/about/events/observabilitycon/2023/?pg=blog&plcmt=body-txt) 的开幕主题演讲中，我们宣布了一系列新更新，让开源可观测性社区更容易、更快速地开始构建并扩展自己的可观测性栈。（全文分 6 个小节展开。）

---

「过去两年里，我们从客户那里听到的最大需求，是让理解可观测性数据变得更简单、把可观测性延伸到应用层，以及获得更深入、带上下文的 analytics，」Grafana Labs CTO Tom Wilkie 说。

我们朝着解决这些问题努力的一种方式，是收购 [Asserts.ai](https://www.asserts.ai/)，其技术将帮助 Grafana Cloud 用户更好地理解自己的可观测性数据，并从基础设施层到应用层更快地发现问题。

我们还宣布 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 正式可用 —— 这是 Grafana Cloud 中开箱即用的方案，让你监控应用并把 MTTR（平均解决时间）降到最低。

「我们的 Application Observability 方案在 Grafana Cloud 中 GA，加上对 Asserts 的收购，是朝着满足那些客户需求、提供更易用、更一体、更有主见的用户体验迈出的一大步，」Wilkie 说。

Grafana Labs 同时也在全线增强 Grafana Cloud，并发布 [Grafana Beyla 1.0](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt) —— 这个基于 eBPF 的开源应用自动插桩项目现已正式可用，让用户能更快上手应用可观测性。查看 [ObservabilityCON 2023 开幕主题演讲](https://grafana.com/about/events/observabilitycon/2023/keynote/?pg=blog&plcmt=body-txt)中的全部公告，并订阅以获知所有 ObservabilityCON 议程何时可点播观看。

## 用 Asserts 关联可观测性数据

我们很激动欢迎 [Asserts.ai](http://Asserts.ai) 加入 Grafana Labs 大家庭。Asserts 是一家致力于提供更轻松探索遥测数据、并从中提炼新洞察以支持更高效根因分析与更快问题解决的初创公司。该公司由 Manoj Acharya 于 2020 年创立，他是 AppDynamics 招聘的第五名工程师，从零构建了那个产品。

Asserts 充当 Prometheus 指标的上下文层，开箱即用地洞察各种系统组件随时间的关系（例如哪个应用运行在哪个 pod、node、namespace 里等等），让用户能更好地理解并穿行于自己的应用与基础设施之间。这一层也被用来构建精巧而易于使用的体验，用于排查告警、查询数据与自动基线化。

在 [Heka.ai](http://Heka.ai)，「Asserts 帮我们快速关联集群中的问题，并暴露出此前未知的遗留问题，」工程经理兼技术负责人 Gabriel Creti 说。「Asserts 还把运维团队的苦活卸载掉了。通过提供预制告警规则与 dashboard，它简化了维护这些内容的痛苦工作。Asserts UI 能直接嵌进 Grafana 这一点一直是个加分项。我们很期待看到它今后成为 LGTM（[Loki](https://grafana.com/oss/loki/?pg=blog&plcmt=body-txt)、[Grafana](https://grafana.com/oss/grafana/?pg=blog&plcmt=body-txt)、[Tempo](https://grafana.com/oss/tempo/?pg=blog&plcmt=body-txt)、[Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)）栈的原生组成部分。」

想进一步了解 Grafana Labs 与 Asserts 的未来，请看[我们的博客文章](https://grafana.com/blog/2023/11/14/grafana-labs-acquires-asserts/?pg=observabilitycon-2023-announcements&plcmt=in-text)，并观看 Asserts 的实操演示。

## 用 Grafana Cloud 做应用可观测性

Grafana Cloud [Application Observability](https://grafana.com/docs/grafana-cloud/monitor-applications/application-observability/?pg=blog&plcmt=body-txt) —— 现已向包括永久免费套餐在内的所有 Grafana Cloud 用户正式可用 —— 为 SRE 与开发者提供开箱即用的体验，加速根因分析并把平均解决时间（MTTR）降到最低。凭借对 OpenTelemetry 与 Prometheus 的原生支持，Application Observability 帮助那些希望避免厂商锁定的组织。

想进一步了解 Application Observability，请看[我们的博客文章](https://grafana.com/blog/2023/11/14/announcing-application-observability-in-grafana-cloud-with-native-support-for-opentelemetry-and-prometheus/?pg=observabilitycon-2023-announcements&plcmt=in-text)，并点播观看 ObservabilityCON 议程「[统一你的应用与基础设施可观测性](https://grafana.com/about/events/observabilitycon/2023/unify-your-application-and-infrastructure-observability/?pg=blog&plcmt=body-txt)」中的演示。

## 用 Grafana Beyla 做基于 eBPF 的自动插桩

为帮用户更快上手应用可观测性，Grafana Labs 推出了开源项目 [Grafana Beyla](https://github.com/grafana/beyla)，随着 [Grafana Beyla 1.0](https://github.com/grafana/beyla) 发布现已 GA。为可观测性给应用插桩，通常需要往部署或包里加上语言 agent、手工添加 tracepoint，然后重新部署。通过在 Kubernetes 中以 DaemonSet 部署 Beyla，你可以用一条命令给所有服务插桩，且无需修改源码。

基于 [eBPF](https://ebpf.io/what-is-ebpf/) —— 它允许你把自写程序挂到 Linux 内核的不同位置 —— Beyla 可对用 Go、C/C++、Rust、Python、Ruby、Java、NodeJS、.NET 等编写的 HTTP/gRPC 应用自动插桩。它提供厂商无关的 Rate-Errors-Duration（RED）指标与 trace，以 OpenTelemetry 格式导出，同时也作为原生 Prometheus 指标暴露。

想进一步了解 Grafana Beyla 1.0 的最新特性，请看[我们的博客文章](https://grafana.com/blog/2023/11/14/grafana-beyla-1.0-release-zero-code-instrumentation-for-application-telemetry-using-ebpf/?pg=observabilitycon-2023-announcements&plcmt=in-text)以及[我们的网站](https://grafana.com/oss/beyla-ebpf/?pg=blog&plcmt=body-txt)。你也可以在 [GitHub](https://github.com/grafana/beyla) 上加入 Beyla 社区。

## 用 Grafana SLO 创建并管理服务等级目标

对 SLO 的兴趣与需求持续增长 —— 根据 [Grafana Labs 2023 可观测性调查](https://grafana.com/observability-survey-2023/?pg=blog&plcmt=body-txt#slos-market-maturity-and-what-comes-next)，超过一半的受访者表示他们正在使用 SLO 或正朝这个方向推进。[Grafana SLO](https://grafana.com/products/cloud/slo/?pg=blog&plcmt=body-txt) 让在 Grafana Cloud 中创建、管理与扩展服务等级目标、SLO dashboard 与错误预算告警变得容易，使用户能监控对客户体验影响最大的服务，并确保它们保持健康。Grafana SLO 的 GA 支持团队通过 API 或 Terraform 以 as-code 方式做 provisioning，并处理全部级联的 recording rule，消除了手工查询管理。

想进一步了解，请阅读我们的 [Grafana SLO 文档](https://grafana.com/docs/grafana-cloud/alerting-and-irm/slo/?pg=blog&plcmt=body-txt)，或点播观看 ObservabilityCON 2023 议程「[用 SLO 驱动的 IRM 优先处理关键资源](https://grafana.com/about/events/observabilitycon/2023/prioritize-critical-resources-with-slo-driven-irm/?pg=blog&plcmt=body-txt)」。

## 新的 Grafana Cloud 成本管理工具

同样在 ObservabilityCON 2023 上，我们在 Grafana Cloud 中引入了新的集中式成本管理中心，配套一整套成本管理工具，让 Grafana Cloud 管理员更容易管理、控制并优化支出。

这套工具直接针对客户反馈开发，引入了两个新特性 —— [Log Volume Explorer](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/analyze-costs/logs-costs/analyze-log-ingestion-log-volume-explorer/?pg=blog&plcmt=body-txt)，用于调查高日志量的来源；以及 [Usage Attribution Report](https://grafana.com/docs/grafana-cloud/cost-management-and-billing/generate-usage-attribution-report/?pg=blog&plcmt=body-txt)，用于按团队分析月度指标用量。两个特性都在 Grafana Cloud 所有层级中提供公开预览。

这套工具中还包含 [Adaptive Metrics](https://grafana.com/products/cloud/metrics/prometheus-cardinality-optimization/?pg=blog&plcmt=body-txt)，现已在 Grafana Cloud 所有层级正式可用，并带来新的交互式 UI，用于应用与移除推荐规则，把未使用与部分使用的指标聚合为更低基数的版本以降低成本。

想了解更多，请阅读我们的 [Grafana Cloud 成本管理博客文章](https://grafana.com/blog/2023/11/14/grafana-cloud-cost-management-tools-for-metrics-logs-and-more/?pg=observabilitycon-2023-announcements&plcmt=in-text)。

## Grafana OSS 与 Grafana Cloud 的 AI/ML 特性

坚持我们「大帐篷」式的开源可观测性路线，Grafana Labs 发布了一个开源 [LLM app](https://github.com/grafana/grafana-llm-app)（公开预览），用于为 Grafana 启用基于大语言模型的扩展。这让开发者可以利用公开数据集、接入自己的 LLM 与向量数据库，并作为社区一起更快更好地在 Grafana 中构建由 LLM 驱动的体验。

此外，AI/ML 也被用于 Grafana Labs 各处的功能开发，优先帮助管理员与开发者消除苦活、解决问题。新的进展包括：

- [Sift](https://grafana.com/blog/2023/09/14/announcing-sift-automated-system-checks-for-faster-incident-response-times-in-grafana-cloud/?pg=observabilitycon-2023-announcements&plcmt=in-text)，Grafana Cloud 中强大的诊断助手，旨在跨指标、日志与追踪数据自动发现事故的促成原因
- [Grafana Incident 自动总结](https://grafana.com/blog/2023/08/28/generative-ai-at-grafana-labs-whats-new-whats-next-and-our-vision-for-the-open-source-community/?pg=observabilitycon-2023-announcements&plcmt=in-text)，一键从事故时间线中提炼关键细节的工具
- 生成式 AI 特性，[帮助创建 dashboard 元数据](https://grafana.com/docs/grafana/latest/dashboards/manage-dashboards/?pg=blog&plcmt=body-txt#set-up-generative-ai-features-for-dashboards)并简化 PromQL 查询编写。

想了解更多，请点播观看 ObservabilityCON 议程「[AI/ML + 开源可观测性](https://grafana.com/about/events/observabilitycon/2023/integration-ai-and-ml-in-oss-observability/?pg=blog&plcmt=body-txt)」。

下图汇总本次主题演讲的公告分布：

```
  ObservabilityCON 2023 开幕主题演讲
  │
  ├── 收购 ────── Asserts.ai（Prometheus 指标的上下文层）
  │                 └─ SAAFE 模型 + 实体关系图 → 并入 Cloud
  │
  ├── GA ──────── Application Observability（含免费套餐）
  │                 ├─ 原生支持 OpenTelemetry
  │                 └─ 原生支持 Prometheus
  │
  ├── GA ──────── Grafana Beyla 1.0（eBPF 自动插桩）
  │                 └─ DaemonSet 一条命令插桩全部服务
  │
  ├── GA ──────── Grafana SLO
  │                 └─ API / Terraform as-code + 级联 recording rule
  │
  ├── 成本管理 ── Log Volume Explorer（公开预览）
  │                Usage Attribution Report（公开预览）
  │                Adaptive Metrics（GA，新交互式 UI）
  │
  └── AI/ML ───── grafana-llm-app（公开预览）
                   Sift / Incident auto-summary / PromQL 生成
```

一条主线贯穿全部公告：把「看得见」推进到「看得懂」，再用成本与 SLO 把可见性变成可管理的运营目标。

> 💡 **译注**：MTTR（mean time to resolution，平均解决时间）是 SRE 领域衡量故障恢复能力的核心指标之一。Application Observability 与 Beyla 都强调「降低 MTTR」，逻辑是缩短从告警触发到定位根因之间的时间，而非缩短修复本身所需的时间 —— 后者往往受组织流程限制。Asserts 提供的实体关系图正是这一段「定位」环节的加速器。

*想获取 ObservabilityCON 2023 的全部最新动态，请在 Twitter 与 LinkedIn 上关注 [Grafana Labs](https://twitter.com/grafana)，或加入 [Grafana Labs Community Slack](https://slack.grafana.com/?pg=observabilitycon-2023-announcements&plcmt=in-text)。*

---

## 总结

**关键结论**

- 为帮用户更快上手应用可观测性，Grafana Labs 推出了开源项目 Grafana Beyla，随着 Grafana Beyla 1.0 发布现已 GA
- 在伦敦 ObservabilityCON 2023 的开幕主题演讲中，我们宣布了一系列新更新，让开源可观测性社区更容易、更快速地开始构建并扩展自己的可观测性栈
- 查看 ObservabilityCON 2023 开幕主题演讲中的全部公告，并订阅以获知所有 ObservabilityCON 议程何时可点播观看

**行文脉络**

- 用 Asserts 关联可观测性数据
- 用 Grafana Cloud 做应用可观测性
- 用 Grafana Beyla 做基于 eBPF 的自动插桩
- 用 Grafana SLO 创建并管理服务等级目标
- 新的 Grafana Cloud 成本管理工具
- Grafana OSS 与 Grafana Cloud 的 AI/ML 特性

*（本段由正文结构与核心要点自动整理。）*
