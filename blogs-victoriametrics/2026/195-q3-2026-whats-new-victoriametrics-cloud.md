# VictoriaMetrics Cloud 2026 Q3 有什么新东西？VictoriaTraces、全新 Overview 与 Monitoring、Logs 和 Traces 的告警，以及即将到来的新 Beta

> 原文标题：What's New in VictoriaMetrics Cloud Q3 2026? VictoriaTraces, a Revamped Overview and Monitoring, Alerting for Logs and Traces, and a new Beta coming soon
> 原文链接：https://victoriametrics.com/blog/q3-2026-whats-new-victoriametrics-cloud/
> 发布日期：2026-11-03

---


## 核心要点

- 实时 KPI：比如对 VictoriaMetrics 实例来说，就是写入速率、活跃 time series、读取速率和 24 小时内的新增 series
- S3 存储：一旦开源版本就绪，我们就会着手在 VictoriaMetrics Cloud 里实现它
- SOC 2：评估仍在进行中
- 2026 年 Q3 是 VictoriaMetrics Cloud 最好的季度之一，这要感谢整个团队，当然也包括开源团队
- 另一个我们非常自豪的功能是新的 Monitoring 页面，我们在 Q2 更新里已经预告过

## 导读

2026 年 Q3 是 VictoriaMetrics Cloud 最好的季度之一，这要感谢整个团队，当然也包括开源团队。一个重大里程碑是：**VictoriaTraces 现在成为 [VictoriaMetrics Cloud](https://victoriametrics.com/products/cloud/) 的一部分**，这意味着完整的 `VictoriaStack` 住在一个托管的地方，一张账单、一套用户已经熟悉的体验。（全文分 8 个小节展开。）

---

除此之外，我们继续在透明度上推进。**Overview 和 Monitoring 页面都做了翻新**，把我们在自己调查部署时看的全部内容展示给用户。我们还加了 **Logs 和 Traces 的告警规则**，为 **VictoriaMetrics Single** 实例启用了 **stream aggregation**，以及更多东西。另外请保持关注，因为我们要为上季度提到的那个*没那么*秘密的项目推出封闭 beta，代号 `Visum`：**我们即将推出的可视化工具**。

照例，如果你错过了我们的**季度直播更新**，可以在这里看完整录像：

我们开始吧！

## VictoriaMetrics Cloud 里的 VictoriaTraces

VictoriaMetrics Cloud 的用户期待一切都是托管的。所以这个季度我们一直在努力，终于提供了一个**完整、集中、覆盖全部信号**的可观测性套件：metrics、logs 和 traces。

有了 VictoriaTraces，完整的 `VictoriaStack` 可以在几分钟内由我们的团队安装并管理好。用户只需要选择类型、区域和一个容量档（tier），部署很快就会跑起来。

几下点击就能部署 VictoriaMetrics、VictoriaLogs 或 VictoriaTraces

### 探索 Span

当我们准备在 VictoriaMetrics Cloud 里发布 VictoriaTraces 时，第一个问题是：我们给用户什么来探索他们的数据？然后团队[开始做这件事](https://github.com/VictoriaMetrics/VictoriaTraces/pull/248)。我们这些在追踪领域待了多年的人可以说，这个 UI 棒极了。

它叫 `VTUI`（当然首先在开源版本里可用），现在已包含在 VictoriaMetrics Cloud 里。这意味着不再需要任何额外的工具。

如果你喜欢现在看到的，就等着看这篇文章结尾会有什么！

在 **Explore** 区域，现在用户可以：

- 在带错误高亮的热力图上选择要调查的**时间范围**
- 按服务、操作、时长、错误、span 类型等**过滤**
- 用 [LogsQL](https://docs.victoriametrics.com/victorialogs/logsql/) **查询**，并有 `Examples`、`Autocomplete` 和 `Tenant selection` 辅助
- 查看 `Query history`，这在调查进行中极其有用

Explore 视图：过滤器、热力图和 trace 列表

Trace 预览，在 Explore 视图右侧打开

Trace 视图：span 时间线、events 和 links

我们最喜欢的特性之一是 `Trace preview`。选中一条 trace 后，会以带色阶的热力图展示它的时长与同一操作的其他 traces 相比处于什么位置，所以它落在哪儿一目了然。它还会展示 `Critical Span`、`Errors` 和全部 `Attributes`，而且不用离开列表。

更深入的调查中，`Trace View` 会展示 span 时间线、critical span、`Events`（即便它们在 OpenTelemetry 里已废弃，我们今天不打开那个潘多拉魔盒）以及 `Links`。

### 发送 Traces

和在每个 VictoriaMetrics Cloud 部署里一样，`Integrations` 只有一次点击的距离。VictoriaTraces 兼容 **OpenTelemetry Collector**，用 [vtagent](https://docs.victoriametrics.com/victoriatraces/vtagent/) 更快，数据也可以在 **Grafana** 或 **Perses** 里可视化（而且很快就能不离开 VictoriaMetrics Cloud 完成！）。

VictoriaTraces 可用的 Integrations

OpenTelemetry Collector 的交互式、可直接粘贴的指南

每份指南都是交互式的、可直接粘贴。想集成 OpenTelemetry 但不想读文档的用户（或者，说实话，不想在这上面烧 token 的用户）可以来这里，复制片段，轻松上手。

### 选择容量档

VictoriaMetrics Cloud 里的 VictoriaTraces 基于开源项目，它的单节点实例已经是**多租户**的，所以开始时不需要集群。和往常一样，容量档基于**计算单元（compute unit）**：用户按需选多少资源，就为这些资源付费。

这套体系的好处之一是，写入或读取的尖峰不额外收费。

当然，部署可以随时**扩缩容**，**备份**和**支持**都包含在内，存储可以按需增长，所以不需要从第一天就承诺一大笔存储。

选择适合负载的容量档（Capacity Tier）

每个档位都会显示它被基准测试过的负载，作为推荐值。

为了帮助选择容量档，我们跑了一些**基准测试**。和所有基准测试一样，请带着保留态度看。外面很多基准测试只测写入。在我们的测试里，我们**同时做读和写**，而且实际上可以说**我们有意偏向多读一些**。这样我们就没有过度承诺：不会宣称每秒摄入 PB 级 span 而一有人跑查询就崩。任何人都可以在 [VictoriaTraces 容量档文档](https://docs.victoriametrics.com/victoriametrics-cloud/deployments/victoriatraces-tiers/)里找到细节和推荐。

我们会继续做这类练习，但如果你需要帮助决定，写给我们，我们会帮你选一个，或者为大体量安排一次 PoC。

准备好看看 traces 在真实环境中的样子了？[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q3-2026-whats-new&utm_content=traces-free-trial)，用一个月的免费试用体验，不需要信用卡。

## 更好的 Overview：一眼看清一切

我们聊让容量档更透明已经有一阵子了。我们在展示组件、metrics 和资源使用，所以是时候改进用户打开部署页面时看到的第一样东西了。

`Overview` 页面现在长这样：

新的 Overview 页面：endpoint、拓扑、KPI、容量和健康状况一眼可见

现在这个页面把对用户相关的一切**一眼**展示出来：

- **基础信息与拓扑**：复制 endpoint 以便更快集成，并检查已部署的拓扑。这对 `Cluster` 部署尤其相关，那里可以看到每个组件及其副本。
- **实时 KPI**：比如对 VictoriaMetrics 实例来说，就是写入速率、活跃 time series、读取速率和 24 小时内的新增 series。
- **资源消耗**：因为我们的容量档基于计算单元，CPU、RAM 和存储可以按组件查看。如果 `vmstorage` 的 RAM 快用完，用户可以开一张支持工单让我们帮忙，或者自己扩容档位。
- **健康状况与告警**，带有跳转到相关页面的链接。
- **最近变更**：展示 `Audit logs` 里最新的事件，比如新建部署或创建访问 token。

我们还翻新了 **Deployments 页面**，这样整个机队都能几下点击管理好。很多用户有多个不同的 VictoriaMetrics 实例——预发环境和生产环境——再加上 VictoriaLogs 和 VictoriaTraces 部署。现在它们全都能在一个页面看到，每一个的相关信息和链接都一眼可得。

新的 Deployments 页面：整个 metrics、logs 和 traces 部署机队汇聚一处

## 更好的 Monitoring：像专家那样做

另一个我们非常自豪的功能是新的 `Monitoring` 页面，我们在 [Q2 更新](https://victoriametrics.com/blog/q2-2026-whats-new-victoriametrics-cloud/)里已经预告过。它原生展示的正是我们在调查问题、或者想知道某个实例表现如何时自己会看的信息。那些遵循过我们[监控指南](https://victoriametrics.com/blog/victoriametrics-monitoring/)的人会认出这些可视化，它们来自公开的 [Grafana 仪表盘](https://grafana.com/orgs/victoriametrics/dashboards)。现在它们被包含进 VictoriaMetrics Cloud 了……**原生地**！

Monitoring 概览，展示一个部署的关键 metrics

每个组件的全部统计

分屏视图，并排对比两个组件

我们发现把它分享给所有人会更好：

- **透明的容量档**：更容易理解为什么某个档位适合（或不适合）某个负载，扩缩容和用量也变得更清楚。
- **按组件拆分**：可以在每个组件自己的标签页上单独查看。
- **所有数据都可用**：所有相关 metrics 都在那里，供你探索。

还有一个很酷的功能：屏幕可以**分割**，一边滚动而另一边固定，便于对比。这非常适合**关联事件**——比如并排看两个组件，找出是什么导致了错误。

## Logs 和 Traces 的告警

这是很多人一直在要的：**VictoriaLogs 和 VictoriaTraces** 的**记录规则与告警规则**。正如我们前面说的，VictoriaMetrics Cloud 用户希望一切都在 Cloud 里托管，所以这是*必须的*。

那些已经在用 metrics 告警的人知道它怎么工作。创建规则（告警规则或记录规则）时会安装一个 `vmalert` 组件。它从部署中读取数据，把结果生成为新的 metrics，而一个可选的 **notifier**（基于 `Alertmanager`）可被部署，把告警发到 Slack、邮件或任意 webhook。读者可以在[告警配置文档](https://docs.victoriametrics.com/victoriametrics-cloud/alertmanager-setup-for-deployment/)里了解更多。

Metrics 告警：`vmalert` 从部署读取数据，把规则结果写回成新的 metrics，并把触发中的告警发给可选的 notifier

对 logs 和 traces，工作方式非常相似，只有一个区别：

- **告警规则**直接在 VictoriaLogs 或 VictoriaTraces 部署上工作。
- 想要**记录规则**，或者让告警状态**在 `vmalert` 重启后仍然保留**，就需要一个 VictoriaMetrics 实例来存结果。

Logs 和 traces 的告警：同样的流程，外加一个可选的、被关联的 VictoriaMetrics 部署，用来存记录规则结果和告警状态

这就是为什么加上了**把 metrics 部署关联到 logs 或 traces 部署**的能力。在配置告警时，它只是另一个可选组件。两个部署必须在同一个区域。

这只是第一步，我们对整体告警体验还有更多计划，请保持关注！

下图示意两条告警链路在「是否需要额外 metrics 存储」上的差别：

```
  Metrics 告警（完整形态）
  ┌──────────────┐   读     ┌──────────┐   写回   ┌──────────────┐
  │ VictoriaMetrics│◀───────│ vmalert  │─────────▶│ VictoriaMetrics│
  │ 部署          │        │          │  (规则结果)│ 部署          │
  └──────────────┘        └────┬─────┘          └──────────────┘
                               │ firing alerts
                               ▼
                        ┌──────────────┐
                        │ Alertmanager │──▶ Slack / Email / Webhook
                        │ (notifier)   │
                        └──────────────┘

  Logs / Traces 告警（告警规则可直接跑；记录规则需额外存储）
  ┌──────────────────┐  读   ┌──────────┐  firing  ┌──────────────┐
  │ VictoriaLogs 或   │──────▶│ vmalert  │─────────▶│ Alertmanager │
  │ VictoriaTraces    │       └────┬─────┘          └──────────────┘
  └──────────────────┘            │ 记录规则结果 / 告警状态
                                  ▼  (可选)
                          ┌──────────────────┐
                          │ VictoriaMetrics  │  ← 必须与前者同区域
                          │ 部署（关联）      │
                          └──────────────────┘
```

> 💡 **译注**：为什么记录规则必须要一个 metrics 后端？因为「记录规则」的输出本身就是一组 time series，天然需要一个支持 PromQL/MetricsQL 的存储来承载，而 VictoriaLogs/VictoriaTraces 的存储模型是针对日志和 span 的。告警状态（pending/firing）也需要持久化，否则 `vmalert` 重启后正在 firing 的告警会「重新计时」，造成告警抖动。

## VictoriaMetrics Single 的 Stream Aggregation

这个季度最后一个大功能，也是客户要求很多的。我们前面聊过记录规则：一个 `vmalert` 读取大量数据并运行可能相当复杂的查询。

但了解 VictoriaMetrics 关键特性的人可能想改用另一个很棒的功能：[stream aggregation](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/)。[这两种机制的区别](https://docs.victoriametrics.com/victoriametrics/stream-aggregation/#recording-rules-alternative)在于**计算发生在什么时候**。

用记录规则，所有原始 series 先被存储，之后再计算。用 stream aggregation，sample 在**内存中即时聚合**，单趟完成，然后只写入聚合结果（原始输入仅当用户选择保留时才写入）。

记录规则：先存储，后计算

Stream aggregation：先计算，后存储

现在它在 Cloud 里的 **VictoriaMetrics Single 实例**上可用了。可以在 `Settings → Advanced settings → Stream aggregation (YAML)` 下配置。它最适合这些情况：

- 某条记录规则因为要扫描很多原始 series 而变慢
- 用户不需要原始 series，只要聚合结果
- 高基数 label 或 scrape 频率把存储撑大了

Stream aggregation 会增加 CPU 和内存负载，所以可能需要更高的容量档。不确定时，联系我们，我们会帮你估算规格。

下图对比两种机制在数据流上的位置差异：

```
  记录规则 (recording rules)
  ┌────────┐  raw   ┌──────────────┐  query   ┌────────┐  write  ┌──────────────┐
  │ 抓取/写入│──────▶│ 原始 series   │─────────▶│ vmalert│────────▶│ 规则结果 series│
  └────────┘        │ (先全量落盘)  │          └────────┘         └──────────────┘
                    └──────────────┘
                    代价: 存储全部原始数据 + 查询时再扫一遍

  Stream aggregation
  ┌────────┐  raw   ┌───────────────────────┐  only agg  ┌──────────────┐
  │ 抓取/写入│──────▶│ 内存中单趟聚合          │──────────▶│ 聚合后 series │
  └────────┘        │ (不落原始数据)          │           └──────────────┘
                    └───────────────────────┘
                    代价: 写入端 CPU/内存更高，但存储和后续查询压力大幅下降
```

## 其他更新、改进与 Bug 修复

和往常一样，有很多来自用户反馈的较小改动：

- **VictoriaLogs 和 VictoriaTraces 的 API 与 Terraform 支持。** 整个技术栈都可以按代码管理，详见 [API](https://docs.victoriametrics.com/victoriametrics-cloud/api/) 和 [Terraform](https://docs.victoriametrics.com/victoriametrics-cloud/integrations/terraform/) 文档。
- **访问 token。** 更好的 token 管理，用系统托管的 token 取代随机生成的。
- **日志实时 tail（live tailing）** 现在在控制台 UI 里可用。我们知道我们的用户（以及创始人！）喜欢这个功能。它随 VLUI 一起提供，但我们需要做一些内部工作才能在 VictoriaMetrics Cloud 里实现。
- **Explore 页面**加了若干 UX 改进。
- **文档**现在包含了规则预设（rule presets）集成，另有一些页面照例在改进。

## 接下来是什么？

### 集群、容量档与更多

我们正在做若干功能，其中一些我们在之前的更新里提过：

- **新的基于计算的模型**：集群已经就绪，我们正在完成实现。扩缩容的阶梯会平滑得多，定价及其周边一切都会好很多。
- **VictoriaLogs 和 VictoriaTraces 的集群**：我们会在发布新的 Metrics 集群之后开始做。就这一周我们还有过一次非常有意思的讨论，所以很快会有消息。
- **SOC 2**：评估仍在进行中。
- **S3 存储**：一旦开源版本就绪，我们就会着手在 VictoriaMetrics Cloud 里实现它。
- **通用 OAuth**：更灵活的认证方式。今天用户可以用邮箱密码或 Google 登录，我们知道 SSO 是很大的需求。这肯定在 roadmap 上。

### 大事：代号 `Visum` 的项目

我们知道：集群、容量档，这些都令人兴奋。但对我们来说，最重磅的是这一个。

我们有 metrics，有 logs，现在还有 traces。所以我们在 VictoriaMetrics Cloud 里把一切都集中了。还需要什么？**一个超酷的可视化工具**。

它的项目名是 **`Visum`**，我们很快就会推出**封闭 beta**（说的是几周，所以确实快了）。它将成为所有可观测性数据的单一入口（single pane of glass）。用户将能够：

- **端到端地查看服务**及其依赖关系
- 按服务读 **RED metrics**
- **下钻到所有信号**并关联它们，靠的是一个新概念：**connection groups**
- 在一个地方对 metrics、logs 和 traces 做**事故调查**
- 把发现保留在**仪表盘**和**notebook** 里
- 与你喜欢的 AI 工具和 agent 集成

Visum：服务依赖、RED metrics，以及下钻到每一个信号，beta 访问只有一次点击的距离

要讲完团队在这个方向上做的所有事情，我们得说上几个小时，所以请保持关注！

想成为第一批试用的人，会在控制台里看到一个 **Request beta access** 按钮。点它，一旦就绪我们就会为你开通！

简单说：VictoriaMetrics Cloud 的 `console` 是用户部署和管理 `VictoriaStack` 的控制平面，而 `Visum` 将是访问那些数据的新门户，所以一切都会在那里找到。

> 💡 **译注**：RED metrics 是服务级监控的一套简化指标集——**R**ate（请求速率）、**E**rrors（错误率）、**D**uration（时长分布）。它和 USE（Utilization/Saturation/Errors，面向资源）是互补的：RED 看「服务对外的表现」，USE 看「资源内部的饱和程度」。

## 下一篇见！

和往常一样，感谢你成为 VictoriaMetrics 社区的一员。用户反馈、bug 报告和功能请求，正是让我们朝着正确方向前进的动力。

准备好试用我们这个季度发布的一切了？[注册 VictoriaMetrics Cloud](https://console.victoriametrics.cloud/signUp?utm_source=blog&utm_medium=blog_post&utm_campaign=q3-2026-whats-new&utm_content=closing-free-trial)，首月免费，不需要信用卡！

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [victoriatraces](https://victoriametrics.com/blog/tags/victoriatraces/)
- [cloud](https://victoriametrics.com/blog/tags/cloud/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [tracing](https://victoriametrics.com/blog/tags/tracing/)
- [roadmap](https://victoriametrics.com/blog/tags/roadmap/)

---

## 总结

**关键结论**

- 实时 KPI：比如对 VictoriaMetrics 实例来说，就是写入速率、活跃 time series、读取速率和 24 小时内的新增 series
- S3 存储：一旦开源版本就绪，我们就会着手在 VictoriaMetrics Cloud 里实现它
- SOC 2：评估仍在进行中

**行文脉络**

- VictoriaMetrics Cloud 里的 VictoriaTraces
- 更好的 Overview：一眼看清一切
- 更好的 Monitoring：像专家那样做
- Logs 和 Traces 的告警
- VictoriaMetrics Single 的 Stream Aggregation
- 其他更新、改进与 Bug 修复
- 接下来是什么？
- 下一篇见！

*（本段由正文结构与核心要点自动整理。）*
