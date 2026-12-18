# OpenTelemetry 终端用户讨论纪要：2023 年 2 月

> 原文标题：OpenTelemetry End-User Discussions Summary for February 2023
> 原文链接：https://opentelemetry.io/blog/2023/end-user-discussions-02/
> 发布日期：2023-02-16

---

## 核心要点

- 会议采用 Lean Coffee 形式，由参与者投票决定讨论主题
- Jaeger UI 已支持 span links 的可视化
- 该规范目前不是优先开发项目，社区希望有维护者推动其实现
- 尾部采样是在 trace 收集完成后，基于完整 trace 的特征进行采样决策的策略
- 它允许 span 之间建立多对多的关系映射，主要用于关联异步运行但相关的 trace

## 导读

本文由 [Henrik Rexed](https://github.com/henrikrexed)（Dynatrace）、[Michael Hausenblas](https://github.com/mhausenblas)（AWS）、[Rynn Mancuso](https://github.com/musingvirtual)（Honeycomb）、[Reese Lee](https://github.com/reese-lee)（New Relic）和 [Adriana Villela](https://github.com/avillela)（Lightstep）联合贡献。（全文分 5 个小节展开。）

---

OpenTelemetry 终端用户小组会议每月召开，分别面向美洲（AMER）、欧洲/中东/非洲（EMEA）和亚太（APAC）用户。

讨论采用 [Lean Coffee 形式](https://agilecoffee.com/leancoffee/)，受邀者在[这样的 Agile Coffee 看板上](http://agile.coffee/?http_ok#3716060f-183a-4966-8da4-60daab2842c4)发布话题，与会者对自己想讨论的话题进行投票。

## 我们讨论了什么

本月讨论的一些有趣话题包括：

- traces 的采样
- 发出业务指标
- 监控 OpenTelemetry Collector 的健康
- OTel Collector 的备份/缓冲能力

## 讨论要点

以下是本月讨论的总结。

### OpenTelemetry Collector

#### 1 - 监控 OTel Collector 的健康

**问：** 关于监控 OTel Collector 的健康或收集 agent 遥测数据的方式，有什么建议吗？

**答：** Collector 可以用来从其他 Collector 收集遥测数据，因此其实不必是另一套独立的遥测系统。用户也应考虑收集多种信号，这样即使某一种信号失效，也能通过另一种信号得到告警。这里有一篇[讨论此话题的文章](https://ref.otel.help/otel-collector-ops/)。

#### 2 - OpAMP 扩展的时间线

**问：** 实现 [OpAMP 规范](https://github.com/open-telemetry/opamp-spec)用于 agent 管理有时间线吗？

**答：** 目前不是最高优先级。如果有社区维护者愿意参与 OpAMP 会很好。进度可跟踪 [issue #16462](https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/16462)。

#### 3 - OTel Collector 的缓冲能力

**问：** 当端点不可用时，OTel Collector 有哪些备份/重试缓冲能力？

**答：** 有一个实验性的[存储扩展](https://github.com/open-telemetry/opentelemetry-collector/tree/232c878cd0a5631cf93f40cbd3fe9c266ed9e6b7/extension/experimental/storage?from_branch=main)正在开发中，用于支持缓冲和数据持久化。

#### 4 - 定期 profiling Collector 以提升性能

**问：** 是否有人在做定期 profile Collector 并持续提升性能的工作？

**答：** 有一个 GitHub action 对 OpenTelemetry Collector 做负载测试，但暂时没有人投入精力改进它。

### OpenTelemetry 语言 API 与 SDK

#### 1 - Go SDK 的时间线

**问：** OTel Go SDK 完全符合规范的时间线是怎样的？

**答：** 在 Go OTel SDK 中，当前进展主要围绕 metrics。日志开发处于冻结状态。metrics SDK 上的主要工作正在进行。要跟踪 Go metrics 的进展，请看 [Metric 项目看板](https://github.com/open-telemetry/opentelemetry-go/projects?query=metric)。metrics 完成后，日志就会被处理。

### OpenTelemetry Traces

#### 1 - traces 的采样

**问：** 有没有办法基于 span 数量做采样？例如：丢弃/截断包含超过 1000 个 span 的单条 trace。

**更多背景：** 有时由于应用本身的问题，某些 trace 会生成大量不需要的 span。OpenTelemetry 中有办法控制这种情况吗？更具体地说，能否设置一个条件：如果某条 trace 的 span 数超过 n，就丢弃或截断 span 数量？

**答：** 尾部采样 processor 提供了一系列采样策略。span 数量就是其中一种策略。你还可以组合多种策略。这是[尾部采样 processor](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/549e115b28292c164eb671618c0ec8b728b69d2a/processor/tailsamplingprocessor/README.md?from_branch=main) 的链接。span 数量策略基于最小 span 数。某些用户可能希望有某种排除策略。

> 💡 **译注**：尾部采样（tail-based sampling）是在 trace 完整结束后、根据整条 trace 的特征决定是否保留的采样方式，与头部采样（head-based sampling，在 trace 开始时就决定）相对，能基于错误、延迟、span 数量等条件做更精细的采样决策，但需要在内存中缓冲整条 trace，代价更高。

#### 2 - span links 的用例

**问：** span links 有哪些用例？

**答：** [span links](https://opentelemetry.io/docs/concepts/signals/traces/#span-links) 用于表示一个或多个 span 之间的因果关系。它是原始 traces 规范的一部分，目前状态已稳定。可用于链接相关但异步运行的 trace。

例如，span links 可用于批处理操作中，把由多个发起 span 触发的 span 关联起来。span 之间可以通过 links 建立多对多映射。Jaeger 的 UI 支持 span links。

### OpenTelemetry Metrics

#### 1 - 支持其他 metrics 格式

**问：** OTel Collector 能否支持从其他库（如 statsd 库）生成的 metrics？

**答：** [OpenTelemetry Collector contrib](https://github.com/open-telemetry/opentelemetry-collector-contrib) 有许多可用于不同类型 metrics 的 [receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver?from_branch=main)。例如，如果你以 Prometheus 格式发出 metrics，可以把 OTel Collector 配置为抓取 Prometheus metrics。还有一个可用的 [statsd receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/receiver/statsdreceiver?from_branch=main)。如果已有的方案能工作，就不必改动。你可以查看 [receiver 列表](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/944d4a82c408d58f9d8ba1a1d4783094301af0de/receiver?from_branch=main)。

#### 2 - 发出业务指标

**问：** 你们用什么信号发出业务指标？例如，在任意时刻发出类似于 counter、但只发一次的东西。

**答：** 有一个[相关 issue](https://github.com/open-telemetry/opentelemetry-specification/issues/2318) 可以跟踪。业务指标的例子比如用户访问某个页面，可以用 counter 跟踪。

### OpenTelemetry 采用与赋能

#### 1 - 提升 APAC 地区的贡献

**问：** 如何提升 APAC 地区的贡献？

**答：** 社区建议：

- 联系现有的 OpenTelemetry 维护者并分享挑战
- 建立一份 APAC 地区维护者名单，方便人们联系
- 举办 OpenTelemetry 用户的本地线下聚会
- 一个好的起点是任意 OTel 仓库中的 `good first issues`，并在 GitHub issues 中寻求帮助
- 加入 [OTel slack 社区](https://communityinviter.com/apps/cloud-native/cncf)并在相关频道发消息

## 其他重要讨论点

社区还讨论了以下重要话题。

### 遥测数据源的自动发现

**问：** OTel Collector 能否自动发现已知源并从中收集遥测数据？

**答：** 想法是让 OTel Collector 自行配置，从已知源收集遥测数据。Prometheus 在 Kubernetes 中有自动服务发现。目前 Collector 中没有解决此问题的现成方案。

有一个 [receiver creator](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/2f469687a6d48b2a9637eba1a751388f7af81f87/receiver/receivercreator/README.md?from_branch=main) 可以在运行时根据观察到的端点是否匹配配置规则来实例化其他 receiver。要使用 receiver creator，必须先配置一个或多个 [observer](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/3b3c4d23ebe578ffd2a30457d1181e3711fc28a8/extension/observer/README.md?from_branch=main)。使用 [Kubernetes observer](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/635d4254a3018eb3ca8f1736e71fcb54f8ed6e5a/extension/observer/k8sobserver?from_branch=main#kubernetes-observer)，用户应该能通过 Kubernetes API 检测并报告 Kubernetes pod、端口和节点端点。

### Azure 中 OTel Collector 的托管模式建议

**问：** 在 Azure 中托管 Collector 以从 Azure App Services 和 Azure Functions 收集遥测数据，有什么建议吗？

**答：** 社区通常依赖微软方面提供最佳实践。曾有一个 [OTel 1.4 版本与 Azure Functions 7 的兼容问题](https://github.com/Azure/azure-functions-host/issues/8938)。

## 会议纪要与录像

如需更深入了解上述话题，请查看：

- [AMER](https://docs.google.com/document/d/1p_FoGbLiDC9VPqqLblJqQtHBn3tr-aPxhu2GaIykU6k) 会议纪要
- [EMEA](https://docs.google.com/document/d/1fh4RWyZ-ScWdwrgpRHO9mnfqLSKfxUTf4wZGdUvnnUM) 会议纪要
- [APAC](https://docs.google.com/document/d/1eDYC97LfvE428cpIf3A_hSGirdNzglPurlxgKCmw8o4) 会议纪要

## 加入我们

如果你有关于在组织内使用 OpenTelemetry 的故事想分享，我们很乐意倾听！分享途径：

- 在 [CNCF 社区 Slack](https://communityinviter.com/apps/cloud-native/cncf) 上加入 [#otel-endusers 频道](https://opentelemetry.io/community/end-user/slack-channel/)
- 加入我们每月的[终端用户讨论组电话](https://opentelemetry.io/community/end-user/discussion-group/)
- [加入我们的 OTel in Practice 环节](https://opentelemetry.io/community/end-user/otel-in-practice/)
- 在 [OpenTelemetry 博客](https://github.com/open-telemetry/opentelemetry.io/blob/954103a7444d691db3967121f0f1cb194af1dccb/README.md#submitting-a-blog-post)上分享你的故事

请务必在 [Mastodon](https://fosstodon.org/@opentelemetry) 和 [Twitter](https://twitter.com/opentelemetry) 上关注 OpenTelemetry，并使用 **#OpenTelemetry** 标签分享你的故事！

---

## 总结

**关键结论**

- 会议采用 Lean Coffee 形式，由参与者投票决定讨论主题
- Jaeger UI 已支持 span links 的可视化
- 该规范目前不是优先开发项目，社区希望有维护者推动其实现

**行文脉络**

- 我们讨论了什么
- 讨论要点
- 其他重要讨论点
- 会议纪要与录像
- 加入我们

*（本段由正文结构与核心要点自动整理。）*
