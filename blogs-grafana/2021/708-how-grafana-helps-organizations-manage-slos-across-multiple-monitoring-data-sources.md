# Grafana 如何帮助组织跨多个监控数据源管理 SLO

> 原文标题：How Grafana helps organizations manage SLOs across multiple monitoring data sources
> 原文链接：https://grafana.com/blog/how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/
> 发布日期：2021-07-24

---

## 核心要点

- SLO 告警的基本做法是**在多个时间窗口上测错误率**：错误预算烧得快就 page 人，烧得慢就开 ticket、工作时间处理。
- Grafana Enterprise 能把 Prometheus 与非 Prometheus 的多个数据源（文中示例为 Grafana Cloud Metrics 与 AppDynamics）拉进同一个总览，用 server-side math 表达式把两路 error budget 合并。
- 合并后可以画出跨 30 天的整体 SLO 曲线，并用内置的 rules-based formatting 高亮 SLI 违约与 error budget 超支。
- 所有 panel 都可导出、可嵌入，便于把 SLO 状态分享给更广的受众。
- Grafana 对可跟踪的 SLI 数量没有硬限制，文中提到最大的客户在环境里跟踪着数万个 SLI。

## 导读

SRE 团队通常用一组 SLI 判断应用是否健康，但 SLI 往往散落在多个监控系统里：一部分在 Prometheus 兼容的指标库，另一部分在 APM 产品里。这篇文章要回答的是：怎么在不迁移数据的前提下，把多处的 error budget 合成为一个可以对外展示、可以告警的 SLO 视图。结论是 Grafana 在查询层做合并——用 server-side math 表达式把不同来源的 SLI 算成一个整体，再配上 rules-based formatting 标出违约，末端接 PagerDuty 之类的系统。读完你会知道这套流程的每个环节落在 Grafana 的哪个能力上，以及什么时候该 page、什么时候只开 ticket。

---

「SLO 是 SRE 最喜欢的词，」Grafana Labs 首席软件工程师 Björn "Beorn" Rabenstein 在 [KubeCon + CloudNativeCon NA 2019 的演讲](https://grafana.com/blog/2019/11/27/kubecon-recap-how-to-include-latency-in-slo-based-alerting/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text)中说。「当然，它对设计决策也很有用——帮你定下正确的目标、用正确的方式设置告警。它的一切都是好的。」

那么，当事情变糟的时候会发生什么？

基于服务级别目标（SLO）做告警，基本思路是在多个时间窗口上测量错误率，然后据此告警：如果你正在快速消耗当月的错误预算，就立刻 page；如果错误预算消耗得足够慢、在上班时间响应也来得及，那就只开一张工单。

站点可靠性工程师（SRE）常常通过密切跟踪一组服务级别指标（SLI）来判断应用的健壮性与性能。本文会讲 Grafana 如何让 SLI 与 error budget 的可视化变得简单，并在 SLO 岌岌可危时容易采取行动。

## 一站式方案

SLI 往往是用多个指标系统和 APM 方案分别度量的。

无论你手上的数据源是否基于 Prometheus，[Grafana Enterprise](https://grafana.com/products/enterprise/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text)——我们面向自管理环境的可观测性技术栈——都有独特的能力把彼此割裂的数据源汇入一个统一总览，再通过 server-side math 表达式把这些信息组合进交互式 dashboard，从而把来自多个来源的 error budget 合并起来。

下图就是这条合并链路：

![Grafana 在查询层用 server-side math 把 Prometheus 兼容数据源与 AppDynamics 的 SLI 合成为一条整体 SLO 曲线，再驱动告警出口。](/images/posts/grafana/708-how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/01-slo-merge.svg)

例如，把 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text#cloud-metrics) 与 AppDynamics 上报的两个 SLI 取最近 30 天数据组合起来，就能得到一张整体 SLO 图表。

- SLI 1 的 error budget [Grafana Cloud Metrics] + SLI 2 的 error budget [AppDynamics]

SLI 违约和 error budget 超支还可以用 Grafana 内置的 rules-based formatting 高亮出来。这些信息随后很容易分享给更广的受众：Grafana 中的所有 panel 都能导出和嵌入，以便在下游系统里复用。

> 💡 **译注**：这里的关键是「查询层合并」而不是「数据层合并」——Grafana 并不把 AppDynamics 的数据搬进 Prometheus，而是在一次查询里分别向两个数据源取数，再用表达式算出一个新序列。好处是不用改数据管道、不用做双写；代价是每次渲染都要打两个后端，跨源查询的延迟和失败面都比单源查询大。高并发的大盘上，这类跨源表达式值得单独评估。

## 创建 SLI 并采取行动

SLI 可以度量单个实体，比如主机、Pod 或服务；也可以借助 metric label 跨多个实体度量。

配合 [Grafana Enterprise Metrics](https://grafana.com/products/enterprise/metrics/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text) 或 [Grafana Cloud Metrics](https://grafana.com/products/cloud/features/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text#cloud-metrics)，基于 Prometheus 的数据源里的 SLI 可以借助 PromQL 的能力构建。Grafana Cloud——我们全托管的可观测性技术栈——和 Grafana Enterprise 也都支持通过 API 或 [Grafana 的新一代告警插件](https://grafana.com/blog/2021/06/14/the-new-unified-alerting-system-for-grafana-everything-you-need-to-know/?pg=how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources&plcmt=in-text)创建和管理 SLI，这两种方式都足够灵活、也都能直接落到行动。

当 SLI 被突破时，可以通过对接 PagerDuty、ProdMon 之类的下游系统或自动化端点，把 SRE 团队叫起来。

至于 page 还是开 ticket，取决于错误预算的燃烧速度：

![同一套 SLI，按 error budget 的燃烧速率分诊：急性故障立即 page，慢性问题走工单。](/images/posts/grafana/708-how-grafana-helps-organizations-manage-slos-across-multiple-monitoring-data-sources/02-burn-rate-triage.svg)

最妙的是？用 Grafana 能跟踪的 SLI 数量没有上限。Grafana 一些最大的客户监控着数千个应用，折算下来是在他们的环境里跟踪数以万计的 SLI。

建立有效的 SLO 与 SLI 是值得引入组织的最佳实践，既能保障系统可用性，又不至于把团队累垮。而 Grafana 让建立和监控这些指标的过程变得顺滑。

*如需 Grafana Enterprise 的演示，请点击* *[此处](https://grafana.com/contact?about=grafana-enterprise-stack&pg=blog&plcmt=in-text)**。或者想注册 Grafana Cloud 免费试用，* *[从这里了解更多](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)**。*

---

## 总结

- **合并发生在查询层**：server-side math 表达式把不同数据源的 SLI 算成一条整体 SLO，原始数据留在原处，不改 ETL、不做双写。
- **告警分诊看燃烧速率**：快烧即 page，慢烧走 ticket；这是 SLO 告警区别于阈值告警的核心，也是抑制告警疲劳的手段。
- **可视化本身就是交付物**：rules-based formatting 标违约、panel 可导出可嵌入，SLO 状态能直接进汇报与下游系统。
- **规模上限不在 Grafana 侧**：文中明确对 SLI 数量没有限制，真正的约束来自各数据源的查询能力和跨源查询成本。
- **版本边界**：跨源合并、Enterprise Metrics、API 管理 SLI 属于 Grafana Enterprise / Cloud 能力，不要假定 OSS 版具有同等支持。
