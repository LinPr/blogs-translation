# Grafana Alerting 视频：如何在 Grafana 9 中创建告警

> 原文标题：Grafana Alerting video: How to create alerts in Grafana 9
> 原文链接：https://grafana.com/blog/grafana-alerting-video-how-to-create-alerts-in-grafana-9/
> 发布日期：2022-08-02

---

## 核心要点

- Grafana 9.0 起，新版 Grafana Alerting 成为所有产品中的默认告警系统，旧的基于 dashboard panel 的「legacy alerting」已被降级为可回滚选项，并将在 Grafana 10 正式移除。
- 三种可创建的规则：**Grafana-managed alert**（Grafana 自身存储并执行，可跨 SQL / Prometheus / InfluxDB 等多个数据源）、**Mimir/Loki-managed alert**（单条 PromQL / LogQL，在 Mimir 或 Loki 的 ruler 上存储与执行，与 Grafana 运行时完全解耦）、**Mimir/Loki recording rule**（预计算昂贵查询的结果）。
- 把查询变成可告警的条件有两条路：**classic condition**（avg / min / max / sum 这类简单聚合，阈值比较）或 **reduce + math expression**（复杂条件、多查询联合判断）。
- 一条 Grafana-managed 规则可同时设置评估间隔（evaluation interval）与持续时间（duration）；示例为每分钟评估一次、持续 5 分钟出现 500 错误才触发。
- Mimir-managed 规则可在 90 秒内建完：Grafana 只作代理，仍是所有告警的统一查看入口；`Save and Exit` 后规则交由 Mimir alert ruler 处理并保存。

## 导读

Grafana 9.0 把告警从「挂在 dashboard panel 上」改成了独立的规则体系，随之而来的是三个容易混淆的对象：谁存储、谁执行、以及条件怎么表达。这篇文章是配套视频的导读，先把三种规则类型分成两类执行位置（Grafana 自身 vs Mimir/Loki 的 ruler），再走一遍两类规则的实际创建流程。读完之后你应该能判断：什么时候该把规则放在 Grafana 里跨数据源算，什么时候该下推到 Mimir 以便在高负载时仍然稳定评估。

---

随着 [Grafana 9.0](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=blog&plcmt=body-txt) 发布，我们推出了全新改进的 [Grafana Alerting](https://grafana.com/products/alerting?pg=blog&plcmt=body-txt) 体验，它现在是所有产品中的默认告警系统。

除了基于社区反馈对 Grafana Alerting 做出重大改进、并提供更[完善的告警文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)来引导用户之外，我们还制作了易于上手的视频教程，帮你开始创建告警。

## Grafana Alerting 中的 3 种告警规则

先来梳理一下你在 Grafana 9.0 中可以创建的[告警规则](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/?pg=blog&plcmt=body-txt)类型：

1. **Grafana-managed alert**

[Grafana-managed 告警](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)是由 Grafana 自己存储并执行的规则。它可以横跨 SQL、Prometheus、InfluxDB 等多个不同的数据源，并能处理复杂条件。

1. **Mimir- 或 Loki-managed alert**

[Mimir 或 Loki 告警](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-mimir-loki-managed-rule/?pg=blog&plcmt=body-txt)只包含一条用 [PromQL](https://grafana.com/blog/2020/02/04/introduction-to-promql-the-prometheus-query-language/?pg=blog&plcmt=body-txt) 或 [LogQL](https://grafana.com/blog/2022/05/12/10-things-you-didnt-know-about-logql/?pg=blog&plcmt=body-txt) 写的查询。这类规则存储在 Mimir 或 Loki 的 ruler 上并由其执行，与 Grafana 运行时本身完全解耦。

1. **Mimir 或 Loki recording rule**

[Recording rule](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-mimir-loki-managed-recording-rule/?pg=blog&plcmt=body-txt)用来预计算昂贵查询的结果。这样得到的查询结果会比每次都重新执行查询快得多。

在下面的视频教程中，我们会聚焦于配置 Grafana-managed 告警和 Mimir-managed 告警。

下图是这三种规则的执行位置差异——同样的「规则」在 Grafana 里定义，但评估发生在两个完全不同的地方：

![Grafana-managed 规则由 Grafana 运行时跨数据源评估；Mimir/Loki-managed 规则与 recording rule 则下推到 Mimir/Loki 的 ruler 上执行，Grafana 退化为定义界面与统一查看入口。](/images/posts/grafana/981-grafana-alerting-video-how-to-create-alerts-in-grafana-9/01-rule-types.svg)

## 如何创建 Grafana-managed 告警

在这支视频教程里，我们基于一个简单查询创建告警：我们想知道 HTTP 服务器是否在返回 500 内部服务器错误。我们有一台 Prometheus 服务器在采集 HTTP 服务器的指标，希望在状态码为 500 时创建告警。

加上一个 rate 函数看出服务器返回 500 内部服务器错误的速率之后，我们需要把数据归约成单值，这条查询才可告警。在 **Operation** 下拉菜单里，我们可以选择 **classic condition**，也可以使用 **reduce and math expression**。

- **Classic conditions** 提供简单的聚合函数，比如 average、min、max 和 sum。它们让我们可以在选定值超过阈值时创建告警。
- **Reduce and math expressions** 让我们可以创建更复杂的告警条件。当我们想用多条查询共同判断告警是否应该触发时，这类表达式尤其有用。（注意：使用 reduce and math expression 时，如果条件是「大于等于 1」，那我们可以只创建一个 reduce 表达式，不需要 math 表达式。）

创建 Grafana-managed 告警时，评估间隔和持续时间都可以设置。我们的示例把这条告警配置为每分钟评估一次，并且只有在持续至少 5 分钟出现 500 内部服务器错误时才触发。

接下来演示会走一遍如何给告警命名、把它组织到文件夹里，然后给规则指定一个[告警组](https://grafana.com/docs/grafana/latest/alerting/alert-groups/?pg=blog&plcmt=body-txt)——这是 Grafana Alerting 中与 Prometheus 里同名概念等价的功能。你还可以给告警规则添加 annotation 和更多上下文，比如 summary 或 runbook。

更多信息请查看 [Grafana-managed 告警文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-grafana-managed-rule/?pg=blog&plcmt=body-txt)。

> 💡 **译注**：这里的 evaluation interval 与 duration 是两个独立的时间概念，新手最容易混淆。`evaluation interval`（示例为 1m）决定「多久算一次」，`duration`（示例为 5m）决定「条件连续成立多久才算触发」——后者在没有数据或值反复抖动时起关键作用，它会先进入 pending 状态，只有持续满足才转到 firing。把两者分开设置的意义在于：评估频率影响告警的灵敏度与后端负载，持续时间则用来抑制瞬时抖动带来的噪声告警。

## 90 秒内创建一条 Mimir-managed 告警规则

如果延迟很高、或者有昂贵的查询在跑，Mimir-managed 告警规则可能会很有用。在这支视频演示里，Grafana 充当代理，成为你所有告警的统一查看入口（single pane of glass）。

要创建一条新的 Mimir 告警规则，点击 **New alert rule** 并选择 **Mimir 或 Loki 告警**。然后用户只需输入规则名称并选择 Mimir 数据源。演示还会展示在创建规则的同时，用 namespace 和 group 给告警规则做逻辑分组有多容易。

在学会如何创建告警查询、定义告警条件之后，演示会带你走一遍如何给告警规则添加 annotation 和更多上下文，比如 summary 或 runbook。用户还可以添加自定义 label，把告警过滤或路由到特定团队。

最后，点击 **Save and Exit** 之后，规则会由 Mimir alert ruler 处理并保存。

更多信息请查看 [Grafana Mimir-managed 告警文档](https://grafana.com/docs/grafana/latest/alerting/alerting-rules/create-mimir-loki-managed-rule/?pg=blog&plcmt=body-txt)。

## 进一步了解 Grafana Alerting

Grafana Alerting 系统中这些全新改进的功能，现在在 Grafana 9 中对所有用户默认启用。虽然 Grafana 用户目前还可以选择[回滚](https://grafana.com/docs/grafana/latest/alerting/migrating-alerts/roll-back/?pg=blog&plcmt=body-txt)到以前基于 dashboard panel 的告警体验（现在称为「legacy alerting」），但我们将在 Grafana 10 中正式移除该功能。

想进一步了解 Grafana Alerting，请阅读 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，或访问 [Grafana Alerting 页面](https://grafana.com/products/alerting/?pg=blog&plcmt=body-txt)。

Grafana Alerting 团队还在 GrafanaCONline 2022 的场次[「Grafana 9 中的告警：有哪些新特性与改进」](https://grafana.com/go/grafanaconline/2022/grafana-cloud-creating-prometheus-style-alerts/?pg=blog&plcmt=body-txt)里深入讲解了最新特性，该场次可按需回看。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、链路和 dashboard 最简单的方式。我们提供慷慨的永久免费额度，以及适配各种用例的套餐。[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

- **先分清「谁执行」再谈「怎么写」**：Grafana-managed 规则由 Grafana 运行时评估，因此能跨多个数据源、能写复杂条件；Mimir/Loki-managed 规则只有一条 PromQL/LogQL，但评估发生在 ruler 上，与 Grafana 解耦——Grafana 挂了规则照样在跑。这不是风格选择，而是故障域选择。
- **`evaluation interval` 与 `duration` 不要混用**：前者是评估频率，后者是条件必须持续成立的时长；示例用 1m + 5m 的组合来过滤瞬时 500 抖动。
- **条件表达式的两条路有明确边界**：简单阈值聚合用 classic condition 就够；一旦需要多条查询联合判断（比如 A 指标高且 B 指标也异常），才上 reduce + math expression；单查询且阈值是「≥1」时连 math 都可以省掉。
- **`alert group` 与 Prometheus 语义对齐**：分组决定评估节奏与通知批次，namespace/group 的分法在 Mimir-managed 规则里同样适用，这让从 Prometheus 迁移过来的规则不必重新组织心智模型。
- **legacy alerting 只是过渡**：Grafana 9 里还能回滚，Grafana 10 就被移除，所以基于 dashboard panel 的老告警需要在此期间完成迁移，不要把它当作长期方案。
