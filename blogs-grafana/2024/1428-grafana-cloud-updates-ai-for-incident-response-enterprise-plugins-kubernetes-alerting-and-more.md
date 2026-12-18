# Grafana Cloud 更新：面向事故响应的 AI、企业级插件、Kubernetes 告警等

> 原文标题：Grafana Cloud updates: AI for incident response, Enterprise plugins, Kubernetes alerting, and more
> 原文链接：https://grafana.com/blog/grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more/
> 发布日期：2024-02-28

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 开源 Caddy 服务器如何用 Grafana Cloud 实现全栈可观测性
- 在 Grafana Labs，我们持续发布新特性，帮助用户充分利用 Grafana Cloud
- 传统的持续剖析提供的是固定间隔上的系统级视图；相比之下，Span Profiles 提供的是针对应用中特定执行范围（例如单个请求或特定的 trace span）的聚焦、动态分析
- Rocky Linux 是一个社区驱动的开源操作系统，由 CIQ（主要赞助方与支持提供方）提供后盾

## 导读

在 Grafana Labs，我们持续发布新特性，帮助用户充分利用 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。以防你错过，这里汇总了所有你应该了解的 Grafana Cloud 新闻、更新与改进。（全文分 9 个小节展开。）

---

## 链路 + 性能剖析：Grafana Cloud 中的 Span Profiles

Span Profiles 特性让你能更深入地同时分析链路（tracing）与性能剖析（profiling）数据。传统的持续剖析提供的是固定间隔上的系统级视图；相比之下，Span Profiles 提供的是针对应用中特定执行范围（例如单个请求或特定的 trace span）的聚焦、动态分析。

用户最终得到的是更细粒度的性能视图，因为 profile 被直接与 trace 关联，从而对应用行为形成完整理解。

在 Grafana Labs 内部使用这套「从 trace 到 profile」的集成方案的头一个月，我们把 CPU 利用率提升了 4 倍、对对象存储的 API 调用减少了 3 倍，并降低了成本 —— 所以我们非常兴奋能把这一特性带给社区！

想更多了解 Span Profiles，请看[我们最近的博客文章](https://grafana.com/blog/2024/02/06/combining-tracing-and-profiling-for-enhanced-observability-introducing-span-profiles/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)。

## Grafana Cloud Logs 中的结构化元数据

有些元数据（尤其是与基础设施相关的元数据）很难嵌入日志行，而它们的高基数意味着无法有效地作为索引 label 存储。（换句话说：你会拖慢索引的性能。）

结构化元数据（structured metadata）是一种把元数据附加到日志上的方式，*无需*建立索引，也无需把它们写进日志行内容本身。有用的例子包括 Kubernetes pod 名称，或其他常用于查询但基数高、在查询时提取代价高昂的 label。结构化元数据还可用于查询日志行中常见的元数据，而不必在查询时应用 parser。

关于如何配置和查询结构化元数据，请见[我们的文档](https://grafana.com/docs/loki/latest/get-started/labels/structured-metadata/?pg=blog&plcmt=body-txt)。

借助底层使用的[结构化元数据](https://grafana.com/docs/grafana-cloud/whats-new/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text#structured-metadata-for-cloud-logs)，Cloud Logs 现在还能为通过我们的 Cloud OTLP endpoint 发送的日志提供简化的语法和更好的查询性能。更多信息见[文档](https://grafana.com/docs/loki/next/send-data/otel/?pg=blog&plcmt=body-txt)。

## Kubernetes Monitoring 中的告警

我们很高兴在 Kubernetes Monitoring 中引入简化的告警体验，帮助你响应 Kubernetes 集群中的事故与异常。

新的告警体验给你一个全面的鸟瞰视图，有效消除 Kubernetes 自动扩缩容与深层告警基础设施带来的复杂性。在 Grafana Cloud 的 Alerts 页面，你可以按 cluster、namespace 与 severity 过滤，而且所有告警都直接链接到它们对应的「cluster 到 container」关系上。换句话说，你可以导航到问题并一键解决它。

想更多了解 Kubernetes Monitoring 中的告警如何工作，请看[我们最近的博客文章](https://grafana.com/blog/2024/02/15/kubernetes-alerting-simplify-anomaly-detection-in-kubernetes-clusters-with-grafana-cloud/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)。

## 面向事故响应的 AI：Sift 新特性

Sift 是 Grafana Cloud 中由机器学习驱动的诊断特性。SRE 与 DevOps 团队可以用 [Sift](https://grafana.com/docs/grafana-cloud/alerting-and-irm/machine-learning/manage/sift/?pg=blog&plcmt=body-txt) 自动化事故调查中的例行部分，例如在日志中搜索新的错误、把最近的部署呈现出来，或识别过载的 Kubernetes 节点。而每一次 Sift 调查都能让你在看到告警或宣布事故时，已经有可用的上下文。

我们最近为 Sift 添加了这些特性：

- 一个首页，用于创建新调查或回看已有、自动生成的调查
- 更多在 Grafana 各处启动 Sift 调查的方式
- [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 中可用的 outgoing webhook，让你把新的 Sift 调查作为 OnCall 升级链的一部分触发
- 用于关联事件的事故时间线（见下图）

以及更多。阅读[我们的博客文章](https://grafana.com/blog/2024/02/21/ai-powered-diagnostics-for-incident-response-new-sift-features-in-grafana-irm/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)了解 Sift 的全部最新能力。

%3Aquality(90)%2F&w=3840&q=75)

## OpenTelemetry 与 Grafana Cloud

我们最近发布了一份[全面指南](https://grafana.com/blog/2024/02/20/how-to-instrument-your-python-application-using-opentelemetry/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)，讲解如何用 OpenTelemetry 对 Python 应用进行插桩。在那篇文章里，我们还演示了如何用 Grafana Cloud 中的 [Application Observability](https://grafana.com/products/cloud/application-observability/?pg=blog&plcmt=body-txt) 应用轻松可视化和监控你的数据。

另外，如果你有兴趣了解 OpenTelemetry 世界里的新东西与新方向，Grafana Labs 首席工程师、OpenTelemetry 维护者 Juraci Paixão Kröhling 在[最近一篇关于 OpenTelemetry 未来的博客](https://grafana.com/blog/2024/01/31/opentelemetry-and-grafana-labs-whats-new-and-whats-next/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)中分享了他的看法。

## 新的企业级插件

我们最近扩充了超过 20 个企业级插件的目录，其中包含 [ServiceNow](https://grafana.com/solutions/servicenow/visualize/?pg=blog&plcmt=body-txt)、[Splunk](https://grafana.com/solutions/splunk/visualize/?pg=blog&plcmt=body-txt)、[Snowflake](https://grafana.com/solutions/snowflake/visualize/?pg=blog&plcmt=body-txt)、[Datadog](https://grafana.com/solutions/datadog/visualize/?pg=blog&plcmt=body-txt)、[MongoDB](https://grafana.com/solutions/mongodb/visualize/?pg=blog&plcmt=body-txt)、[Oracle](https://grafana.com/solutions/oracle-database/visualize/?pg=blog&plcmt=body-txt)、[New Relic](https://grafana.com/solutions/new-relic/visualize/?pg=blog&plcmt=body-txt)、[Dynatrace](https://grafana.com/solutions/dynatrace/visualize/?pg=blog&plcmt=body-txt)、[Wavefront](https://grafana.com/solutions/wavefront/visualize/?pg=blog&plcmt=body-txt) 与 [AppDynamics](https://grafana.com/solutions/appdynamics/visualize/?pg=blog&plcmt=body-txt)。所有企业级插件都由 Grafana Labs 提供完整支持，并在 Grafana Cloud 的所有套餐中可用（包括我们慷慨的永久免费套餐）—— 这是我们在 [GrafanaCON 2023](https://grafana.com/blog/2023/06/13/grafanacon-2023-a-guide-to-all-the-big-announcements-from-grafana-labs/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text#more-features-added-to-grafana-clouds-free-tier)上宣布的更新。以下是最新加入的几个：

### Sumo Logic

[Sumo Logic 企业级插件](https://grafana.com/solutions/sumo-logic/visualize/?pg=blog&plcmt=body-txt)让你能在 Grafana Cloud 中探索并可视化 Sumo Logic 的日志与指标。Grafana 还提供 annotation 与告警能力，让用户能基于指标与日志数据设置告警。更多内容见[我们最近的博客文章](https://grafana.com/blog/2024/02/01/visualize-sumo-logic-metrics-and-logs-with-grafana-introducing-the-sumo-logic-enterprise-plugin/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)。

### PagerDuty

PagerDuty 企业级插件（public preview 中）让你能在 Grafana 中查询事故数据，或用 annotation 可视化事故。关于如何配置这个数据源插件，请见[我们的文档](https://grafana.com/docs/plugins/grafana-pagerduty-datasource/latest/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

## Grafana Cloud 集成更新

### Rocky Linux

[Rocky Linux](https://rockylinux.org/) 是一个社区驱动的开源操作系统，由 CIQ（主要赞助方与支持提供方）提供后盾。对那些在寻找 Red Hat Enterprise Linux（RHEL）下游二进制兼容方案的人来说，这是一个强有力的替代选择。

你现在可以用 Grafana Cloud 中已有的 [Linux 集成](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-linux-node/?pg=blog&plcmt=body-txt)监控 Rocky Linux。具体做法见[我们最近的博客文章](https://grafana.com/blog/2024/02/22/easily-monitor-your-rocky-linux-server-using-the-linux-integration-for-grafana-cloud/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)。

%3Aquality(90)%2F&w=3840&q=75)

## Grafana Cloud 中的多栈数据源

如果你的指标或日志分散存放在不同 tenant 中，跨多个数据源查询会很麻烦。多栈数据源（public preview 中）让你可以配置一个包含多个 tenant 的数据源，从而同时跨不同 stack 查询数据。

想了解更多，请阅读[多栈数据源文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/multi-stack-data-sources/?pg=blog&plcmt=body-txt)。

*注意：如果你用的是 Grafana Cloud Free，该特性可用，但由于典型情况下只有一个 stack 的限制，适用场景可能较少。*

## 有趣的用例

看看 Grafana Cloud 的实际应用：

- [如何用 Grafana Cloud 监控家庭 VPN](https://grafana.com/blog/2024/02/23/how-to-monitor-a-home-vpn-from-anywhere-with-grafana-cloud/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)

  Grafana Labs 资深解决方案工程师 Brian LeBlanc 最近在 homelab 里琢磨一个真实世界的问题：出门在外时访问家庭网络，同时保持安全。了解他如何用 Grafana Cloud 随时随地监控自己的 VPN。

%3Aquality(90)%2F&w=3840&q=75)

- [开源 Caddy 服务器如何用 Grafana Cloud 实现全栈可观测性](https://grafana.com/blog/2024/02/21/how-the-open-source-caddy-server-uses-grafana-cloud-for-full-stack-observability/?pg=grafana-cloud-updates-ai-for-incident-response-enterprise-plugins-kubernetes-alerting-and-more&plcmt=in-text)

  看看开源 Caddy 服务器背后的团队为什么选择 Grafana Cloud Pro 作为他们的端到端可观测性方案。

%3Aquality(90)%2F&w=3840&q=75)

下图把这期更新按「数据形态」分类，方便对照你现在关心的部分：

```
 ┌──────────────────────────────────────────────────────────────┐
 │ 信号层（profiles / logs / traces / metrics）                  │
 │  · Span Profiles：把 profile 挂到具体 trace span 上           │
 │  · Structured metadata：高基数元数据不进索引，仍可查          │
 │  · Cloud OTLP endpoint：日志走 OTLP 也能用上结构化元数据       │
 ├──────────────────────────────────────────────────────────────┤
 │ 告警与响应层                                                  │
 │  · Kubernetes Monitoring 内置简化告警（一键跳转到出问题的容器）│
 │  · Sift：ML 驱动的调查（首页 / 更多入口 / OnCall webhook / 时间线）│
 ├──────────────────────────────────────────────────────────────┤
 │ 数据接入与查询层                                              │
 │  · 20+ 企业级插件（新增 Sumo Logic、PagerDuty 预览）           │
 │  · 多栈数据源：一个数据源跨多个 tenant 同时查询                │
 ├──────────────────────────────────────────────────────────────┤
 │ 集成（开箱即用的采集 + 仪表盘 + 告警）                          │
 │  · Rocky Linux 走已有的 Linux integration                     │
 └──────────────────────────────────────────────────────────────┘
```

其中「多栈数据源」和「结构化元数据」解决的其实是同一类问题的两端：一个解决数据**存在哪**，一个解决元数据**怎么存才不拖慢查询**。

> 💡 **译注**：结构化元数据（structured metadata）是 Loki 2.9 引入、在 Loki 3.0 中成熟的重要机制，理解它的关键是区分「label」「metadata」「日志行内容」三者的定位。label 进索引，查询最快但基数必须低（否则索引爆炸）；日志行内容里的信息不建索引，查询时需要 `| json`、`| logfmt` 之类 parser 现场解析，CPU 开销大；structured metadata 则介于两者之间 —— 不建索引，但作为独立字段随日志一起存储，可以按需过滤。典型用法就是把 `k8s.pod.name` 这类「基数高但经常用来过滤」的字段放进去。另外注意文中的 Span Profiles 说的是「从 trace 跳到 profile」，这是 Pyroscope 与 Tempo 打通后的能力，属于「同时看两类信号」而非单纯多存一份数据。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、链路、仪表盘等能力最简单的方式。我们提供慷慨的永久免费套餐，以及适配各种场景的方案。* *[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 开源 Caddy 服务器如何用 Grafana Cloud 实现全栈可观测性
- 在 Grafana Labs，我们持续发布新特性，帮助用户充分利用 Grafana Cloud

**行文脉络**

- 链路 + 性能剖析：Grafana Cloud 中的 Span Profiles
- Grafana Cloud Logs 中的结构化元数据
- Kubernetes Monitoring 中的告警
- 面向事故响应的 AI：Sift 新特性
- OpenTelemetry 与 Grafana Cloud
- 新的企业级插件
- Grafana Cloud 集成更新
- Grafana Cloud 中的多栈数据源

*（本段由正文结构与核心要点自动整理。）*
