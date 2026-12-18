# 别了，worldPing；你好，Grafana Cloud synthetic monitoring

> 原文标题：Farewell, worldPing. Hello, Grafana Cloud synthetic monitoring!
> 原文链接：https://grafana.com/blog/farewell-worldping-hello-grafana-cloud-synthetic-monitoring/
> 发布日期：2021-02-02

---

## 核心要点

- worldPing 是 Grafana Labs 历史上发布的第一个产品，如今由 Grafana Cloud synthetic monitoring 接替；后者构建在 Prometheus blackbox exporter 之上。
- worldPing 将于 2021 年 4 月 1 日下线：当天所有 public probe 停用，检查与告警随之失效，不再产生新数据，也不会再触发任何告警。
- synthetic monitoring 相比 worldPing 多出四项关键能力：Prometheus 指标入库、每次检查附带 Loki 日志、与其它指标日志数据在同一查询与 dashboard 中关联、更丰富的 blackbox 检查（SSL 证书到期、TCP/HTTP、Ping、DNS）。
- 告警模型从 Grafana dashboard alert 换成 Prometheus 式告警，内置 HighSensitivity（5% probe 失败 5 分钟）、MedSensitivity（10%）、LowSensitivity（25%）三档默认灵敏度，且必须先在 Alertmanager 里配好路由才会真正触发。
- 计费模型从「按检查数计价」变为「按活跃序列计价」：不同检查类型发布的指标数量不同，同一类检查在 worldPing 里同价、在 synthetic monitoring 里可能不同价。
- public probe 数量从 23 个降到 21 个，城市位置略有差异；private probe 仍可自建。

## 导读

这篇是一次产品交接公告：上线近七年的 worldPing 要退休了，接下它的是基于 Prometheus 生态重建的 Grafana Cloud synthetic monitoring。文章回答的是两个问题——为什么换，以及作为 worldPing 用户我该做什么。答案分别是：worldPing 是独立产品、独立计费、独立告警模型的孤岛，而 synthetic monitoring 把检查结果变成普通的 Prometheus 指标和 Loki 日志，从而能和你的其它可观测性数据在同一个 dashboard 里关联；以及，2021 年 4 月 1 日之前把检查迁到 synthetic monitoring，越早越好。读完你会清楚两代产品在检查创建方式、告警灵敏度、探针位置和计费口径上的具体差异。

---

我们中的很多人都会对过去做过的项目念念不忘……对我来说，那是一个用 ML/AI 帮销售团队在外勤时更快做决策的移动端 dashboard（我知道这很极客……但那是我刚入行做 UX 设计师时的头几个项目之一，我对它有很多美好的回忆）。

对 Grafana Labs 团队的很多成员来说，那个让人怀念的项目就是 worldPing。说个有趣的冷知识：worldPing 是我们对外发布的第一个产品！

然而，过去几年里 Grafana Labs 作为一家公司变化很大。我们已经超越了最初的产品线——托管 Grafana 和 worldPing。如今我们的产品生态包括 [Prometheus](https://grafana.com/oss/prometheus/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text) 和 [Graphite](https://grafana.com/oss/graphite/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)（指标）、[Loki](https://grafana.com/oss/loki/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)（日志）、[Tempo](https://grafana.com/oss/tempo/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)（链路），当然还有更明亮、更好的各代 Grafana。

我们的商业模式也演进了。比如，[Grafana Cloud 现在有免费额度](https://grafana.com/blog/2021/01/12/the-new-grafana-cloud-the-only-composable-observability-stack-for-metrics-logs-and-traces-now-with-free-and-paid-plans-to-suit-every-use-case/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)，每月包含最多 10,000 条活跃序列的指标和 50GB 日志。如今没有了成本门槛，任何人都可以快速开始监控自己的服务、配置告警，并在 metrics、logs、traces 之间切换来排障。

Grafana Cloud 近期新增的可观测性特性之一是 [synthetic monitoring](https://grafana.com/products/cloud/features/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text#synthetic-monitoring)，它是一个构建在 Prometheus blackbox exporter 之上的应用。因此，synthetic monitoring 是 worldPing 更新、更健壮的继任者。

## Synthetic monitoring：全新且改进的 worldPing

worldPing 的大部分功能都被 synthetic monitoring 继承了：你可以持续测试、存储并告警你的互联网应用的全球性能与可用性，从而定位问题、立即修复，改善用户体验。

synthetic monitoring 着力于降低复杂度，同时利用 Grafana Cloud 的能力。worldPing 的大部分能力在 synthetic monitoring 中都有。此外，Grafana Cloud synthetic monitoring 还包含这些关键增强：

- 在 Grafana Cloud 中采集并存储 Prometheus 指标
- 每次检查都生成 Loki 日志，同样存储在你自己的 Grafana Cloud 里，方便与指标一起排障
- 能够在查询和自定义 dashboard 中，把 synthetic monitoring 的数据与其它指标、日志数据关联起来
- 扩展的 blackbox 监控能力与更多关键指标，例如 SSL 证书到期时间、基于 TCP 和 HTTP 的检查，以及 Ping 和 DNS 检查
- Prometheus 风格的告警，通过合适的通知方式把告警送给合适的人

## 让 worldPing 落幕

随着 Grafana Cloud synthetic monitoring 的发布，我们也将废弃 worldPing 服务。让我们一起默哀片刻，纪念这位迟暮而伟大的 worldPing，以及 Grafana Labs 作为一家公司旅程的起点。

好，默哀结束。我们非常期待你去试试 synthetic monitoring——如果你还没注册，也去试试 Grafana Cloud！

## 我是 worldPing 用户，这对我来说意味着什么？

我们计划在 2021 年 4 月 1 日下线 worldPing 服务。这一天，我们会停用 worldPing 中所有 public probe，你的检查和告警会随之停用。你的检查不会再产生新数据，你在 worldPing 里创建的任何告警都不会再触发。

为了确保从 worldPing 平滑过渡到 synthetic monitoring，我们鼓励你立刻在 Grafana Cloud 账号里开始使用 synthetic monitoring。synthetic monitoring 在 Grafana Cloud 中默认可用。

进入 synthetic monitoring 后，只要点击「get started」按钮就可以开始创建检查了！读一读这篇关于[快速上手 synthetic monitoring](https://grafana.com/blog/2021/01/27/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text) 的博客，以及我们的 [synthetic monitoring 文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

如果你目前没有在使用 Grafana Cloud，可以[注册 Pro 方案的 14 天免费试用](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)，体验不限量的指标、日志和用户，长期保留，团队协作特性等等。试用结束后，你会自动转入新的免费额度，可以免费访问我们的可组合可观测性平台，包含最多 10,000 条活跃序列、50GB 日志，指标与日志保留 14 天。[在官网上了解更多关于免费与 Pro 方案的信息](https://grafana.com/products/cloud/?pg=hp&plcmt=hero-btn1)。

## worldPing 与 synthetic monitoring 的差异

虽然两个应用都是为了给你一个从外部视角监控服务与系统的工具，但在功能与体验上有几处关键差异值得注意（除了我上面描述的、synthetic monitoring 构建在 Prometheus 之上所带来的好处）。我们的 [synthetic monitoring 文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/getting-started-from-wp/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)对这些差异有更详细的说明，这里我简要列一下。

第一，如果你想给同一个端点创建几种不同类型的检查（HTTP、DNS、TCP、Ping），体验略有不同。在 worldPing 里，你输入一个端点，系统返回一个表单，你可以在其中为该端点创建不同类型的检查。

当所有配置项都堆在一个页面上时，这个表单就变得难以管理了（见下图）。

在 synthetic monitoring 里，如果你想给单个端点创建多种检查类型，就必须分别创建每一个检查（见下图）。如果你有很多端点和很多检查要配，可以通过 jsonnet 或 terraform 来做。请期待我们后续的博客文章，由 Grafana SRE 团队成员撰写！

另一个关键差异是告警的设置方式。worldPing 的告警构建在 Grafana dashboard alert 之上，并且在你创建检查时配置。如果你想给每一个检查都配告警，那就每次创建检查时都得填一遍告警条件（见下图，Health 部分）。你还会受限于 UI 里可用的告警规则（例如「如果有 X 个或更多 probe 连续 X 次或更多检查报告连接错误，则健康状态标记为 down」），而且接收告警只有一种方式：邮件。

在 synthetic monitoring 里，告警构建在 Prometheus 告警之上，也叫 Grafana Cloud alerting。我们提供三档默认告警灵敏度，可以加到检查上。默认告警灵敏度如下：

- **HighSensitivity**：如果 5% 的 probe 失败持续 5 分钟，则触发告警〔通过你已经配置好的路由〕
- **MedSensitivity**：如果 10% 的 probe 失败持续 5 分钟，则触发告警〔通过你已经配置好的路由〕
- **LowSensitivity**：如果 25% 的 probe 失败持续 5 分钟，则触发告警〔通过你已经配置好的路由〕

你可以在 synthetic monitoring 的 alerts 标签页查看并编辑这些默认告警（见下图）。

要让这些告警真正触发，你必须完成两步：

1. 为告警配置路由。你可以在 Grafana Cloud alerting 的 Alertmanager 标签页里做这件事。[参见我们的文档](https://grafana.com/docs/grafana-cloud/synthetic-monitoring/synthetic-monitoring-alerting/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)。

2. 当你创建想要告警的检查时，必须在检查表单的 Alerting 区域从下拉菜单中选择一档默认告警灵敏度（见下图）。

如果这些告警不能满足你的需求，欢迎你用 PromQL 在 Grafana Cloud alerting 里写自己的告警（见下图）。

还有一个小差异是可用于检查的 public probe 的数量与位置。worldPing 提供 23 个 public probe 可选，synthetic monitoring 提供 21 个。很多位置是相似的，但有些 probe 位于同一个国家或地区、却是不同的城市。和在 worldPing 里一样，你可以自建 private probe（synthetic monitoring 里创建 private probe 的表单见下图）。

worldPing 与 synthetic monitoring 的最后一个差异是应用的计价方式。worldPing 是一个独立应用，有自己的定价结构。基本上，worldPing 就是把检查简单地换算成美元：一定数量的检查对应一定数量的钱。

由于 synthetic monitoring 是 Grafana Cloud 的一个特性，从 synthetic monitoring 发布的指标和日志，与发布到你 Grafana Cloud 的其它指标和日志同价。指标和日志被换算成活跃序列，再换算成美元。[在这里了解更多关于活跃序列的说明](https://grafana.com/docs/grafana-cloud/billing-and-usage/metrics/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)。最需要知道的一点是：在 worldPing 里所有检查同价，而在 synthetic monitoring 里不同检查类型的价格不同。不同检查类型发布的指标不同，一个 HTTP 检查可能发布更多指标 → 产生更多活跃序列 → 因此每个检查花更多钱。

为了帮你理解检查选项与活跃序列之间的关联，我们在 synthetic monitoring UI 里做了一个好用的小计算器，展示你正在创建的检查会跑多少检查、指标、日志和活跃序列（见下图）。

我知道这段关于计价的解释听起来可能有点吓人，但别慌！首先，已经从 worldPing 切到 synthetic monitoring 的客户，实际上付得比之前更少。其次，Grafana Cloud 的免费方案包含最多 10,000 条活跃序列，其中就包括 synthetic monitoring。所以如果你是免费用 worldPing 的，同样有办法免费用 synthetic monitoring。

> 💡 **译注**：从「按检查数计费」到「按活跃序列计费」，本质上是把计费口径从「你让系统做了多少次探测」换成了「你让系统存了多少条时间序列」。这个口径之所以更合理，是因为 synthetic monitoring 的检查结果就是普通的 Prometheus 指标——一次 HTTP 检查会产出 `probe_success`、`probe_duration_seconds`、各阶段的 `probe_http_*` 等一串序列，检查类型越复杂，序列越多。对用户的实际影响是：迁移时不能只数「我有多少个检查」，而要提前用 UI 里的计算器估一遍活跃序列，否则账单会和预期差很远。

## 别了，worldPing！

4 月 1 日，就是我们和 worldPing 这位老朋友道别的日子。我们会让她安息，深深怀念她，然后继续前行。幸运的是，我们所有人都能用一个很棒的替代品。在这篇博客里学习如何[上手 synthetic monitoring](https://grafana.com/blog/2021/01/27/how-to-get-started-quickly-with-the-new-synthetic-monitoring-feature-in-grafana-cloud/?pg=farewell-worldping-hello-grafana-cloud-synthetic-monitoring&plcmt=in-text)。如果还没试过，去你现有的 Grafana Cloud 实例里看看 synthetic monitoring，或者[今天就注册 Grafana Cloud](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=in-text)！

---

## 总结

- **这是「产品并入平台」的典型案例**：worldPing 作为独立应用有独立的价格、独立的告警、独立的数据落点；synthetic monitoring 把这些全部并入 Grafana Cloud 的指标与日志体系，代价是计费口径和配置流程都变了。
- **4 月 1 日是硬期限**：public probe 一停，检查不再产生数据、告警不再触发，而且不会自动帮你迁移——检查需要重建。
- **告警要多做一步**：三档默认灵敏度只是「规则模板」，没有在 Alertmanager 里配好 routing，规则命中了也发不出去。这是从 worldPing 迁过来最容易漏的一步。
- **迁移前先算活跃序列**：不同检查类型发布的指标数不同，按「检查个数」估算一定会低估成本；用创建检查时的计算器先量一遍。
- **能力上是净增益**：Prometheus 指标 + Loki 日志 + 与其它数据同 dashboard 关联，这三点让外部探测的结果第一次能和内部指标放在一起看。
