# Grafana Alerting：用 Grafana 托管的 recording rule 省时省力

> 原文标题：Grafana Alerting: Save time and effort with Grafana-managed recording rules
> 原文链接：https://grafana.com/blog/grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules/
> 发布日期：2024-12-04

---


## 核心要点

- 自 Grafana 9 中改版以来，Grafana Alerting 一直在稳定增长和被采用
- 如果你想了解更多，请查阅 Grafana Alerting 文档，或观看 GrafanaCON 2024 上关于 Grafana Alerting 演进的分享
- 最终，我们希望 Grafana 托管的 recording rule 成为 ERQ 的超集，那时我们会构建两者之间的自动化迁移路径，最终废弃 ERQ
- recording rule 只支持单一目标
- 启用该功能，并在 Grafana 的 config.ini 中提供目标凭据

## 导读

自 [Grafana 9 中改版](https://grafana.com/blog/2022/06/14/grafana-9.0-release-oss-and-cloud-features/?pg=grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules&plcmt=in-text#grafana-alerting-improvements)以来，Grafana Alerting 一直在稳定增长和被采用。此后，我们一直忙于让你的告警更健壮、更可靠、更易管理。（全文分 6 个小节展开。）

---

在这个过程中，Grafana Alerting 借鉴了 Prometheus 的一些概念。Prometheus 的告警模型广为人知且灵活，而在 Grafana Alerting 中，我们希望把同样的灵活性带给所有 Grafana 数据源。

正因如此，我们很高兴向你介绍 **Grafana 托管的 recording rule（Grafana-managed recording rules）**——Grafana Alerting 中一个强大的新工具，在 Grafana 11.3 中加入，能在搭建和管理事件响应方面为你节省时间和精力。

## 什么是 recording rule？

你有昂贵或缓慢的数据源查询吗？你是否厌倦了把所有 dashboard 里都塞进同一个慢查询，而且每次打开页面都要等同一个查询反复运行？

你可以用 recording rule 来解决这个问题。引用 [Prometheus 文档](https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/#recording-rules)的说法：「Recording rule 让你可以预先计算那些经常需要或计算昂贵的表达式，并把结果保存为一组新的时间序列。」

有了 recording rule，你可以让 Grafana 在后台执行任意数据源查询，并把结果保存到指定的 Prometheus 时序数据库中。

由于构建在强大的 Grafana Alerting 规则引擎之上，结果会在后台自动保持最新。然后你可以更新 dashboard 和告警规则，改为快速查询那个已保存的序列，从而对慢而昂贵的查询去重，并加速你的 dashboard。

## 我还能用 recording rule 做什么？

除了上面列出的好处，Grafana 托管的 recording rule 还能做这些事：

- **降低云成本。** 如果你用的数据源按查询计费，你可以用 recording rule 降低运行 Grafana 的整体成本。把最昂贵的查询记录进 Prometheus，就能减少 Grafana 访问该数据源的次数，从而为同一份数据构建许多 dashboard，而查询只付一次钱。这有助于在你想写多少 dashboard 就写多少的同时，把可观测性成本保持在低位。
- **查询多个数据源并用表达式合并结果。** 如果你需要合并两个不同的信息来源，可以在同一条规则里混合使用多个数据源查询，就像在 dashboard panel 里那样。然后你可以把合并结果写入 Prometheus 以便后续快速访问。
- **在不承诺完整迁移的前提下试用 Prometheus。** 如果你不确定从哪儿开始用 Prometheus，Grafana 托管的 recording rule 支持从[任何 Grafana Alerting 支持的数据源](https://grafana.com/grafana/plugins/data-source-plugins/?features=alerting&pg=grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules&plcmt=in-text)读取，并把结果保存进 Prometheus。你可以在真实的自己数据上 ETL 一部分数据，用来试验 Prometheus 驱动的 dashboard，或者开始学 PromQL。我们希望这个功能能改善那些有兴趣更换数据存储位置的现有 Grafana 用户的上手体验。

## 如何开始？

为了保持运维轻量，Grafana 并不内置时序数据库。你需要自备一个兼容 Prometheus 的数据库（例如 [Grafana Mimir](https://grafana.com/oss/mimir/?pg=blog&plcmt=body-txt)）来存储 recording rule 的求值结果。

你可以先启用 `grafanaManagedRecordingRules` feature toggle。

目前，recording rule 只支持单一目标。启用该功能，并在 Grafana 的 `config.ini` 中提供目标凭据：

```ini
[recording_rules]

enabled = true

url = http://my-example-prometheus.local:9090/api/prom/push

basic_auth_username = my-user

basic_auth_password = my-pass

[recording_rules.custom_headers]

X-My-Header = MyValue
```

然后，你可以在 Alerting UI 中针对任何兼容告警的数据源创建 recording rule。

与[告警规则](https://grafana.com/docs/grafana/latest/alerting/fundamentals/alert-rules/?pg=blog&plcmt=body-txt)很像，你的数据需要被折叠成类似 Prometheus instant query 的形式。对大多数数据源查询，在前面加一个 `Reduce` 表达式就能轻松做到。这对大多数 Grafana Alerting 用户应该很熟悉。

处理涉及多个查询的更复杂表达式时，你可以点击查询构建器中的 **Set as recording rule output**，标记你想记录的那个表达式。

Recording rule 被建模为现有 Grafana 告警规则的扩展。这意味着你可以用与告警规则完全一样的方式查看、搜索和管理它们。

Grafana 的规则组（rule group）和文件夹可以混合包含告警规则与 recording rule。如果你以代码方式定义告警，recording rule 也支持你正在使用的所有 provisioning 系统和 API。

下图示意 recording rule 如何把「昂贵查询」变成「廉价读取」：

```
  之前：每个 dashboard 各自打一次昂贵查询
  ┌──────────┐  ┌──────────┐  ┌──────────┐
  │ dash A   │  │ dash B   │  │ dash C   │
  └────┬─────┘  └────┬─────┘  └────┬─────┘
       └─────────────┼─────────────┘
                     ▼   每次都执行（慢 / 按查询计费）
            ┌──────────────────┐
            │ 昂贵数据源查询   │
            └──────────────────┘

  之后：后台算一次，存成 Prometheus 序列
            ┌──────────────────┐
            │ 昂贵数据源查询   │  ← 每分钟仅一次
            └────────┬─────────┘
                     ▼ recording rule 写入
            ┌──────────────────┐
            │ Prometheus/Mimir │  my_recorded_kube_cpu_usage_by_namespace
            └────────┬─────────┘
       ┌─────────────┼─────────────┐
       ▼             ▼             ▼
  ┌──────────┐  ┌──────────┐  ┌──────────┐
  │ dash A   │  │ dash B   │  │ dash C   │  廉价读取
  └──────────┘  └──────────┘  └──────────┘
```

下面的截图里，你可以看到单个表达式已被选为规则输出：

以及在第二张图中，左侧表达式显示了 **Set as recording rule output** 操作链接。

假设我们经常想可视化若干 Kubernetes Pod 的 CPU 使用率、按 namespace 拆分。如果我们在多个 dashboard 里做同样的查询，把它记录下来就很合理：

然后我们就可以用 `my_recorded_kube_cpu_usage_by_namespace` 引用这份数据。下面是底层查询与记录序列并排的样子：

你可以看到记录的数据非常贴近被查询的数据。这条 recording rule 保留了原查询的每一个维度——和告警规则一样，你只需一条规则就能查询许多序列。

注意记录下来的序列也继承了原查询的标签。这意味着你仍然可以像以前一样对记录数据做关联和过滤！同时也要注意，同一个标签匹配器对原序列和记录序列都有效：`namespace=~"kube-system|loki|robot-shop"`。

把记录数据直接叠加在原查询上时，常常会看到「采样滞后」。这是因为 recording rule 每分钟运行一次，未必能和你从浏览器发出查询的时刻完美对齐。对高方差数据尤其常见。要减少采样滞后，可以尝试提高 recording rule 的求值间隔。

## 那企业版 recorded query 呢？

对 Grafana Enterprise 用户来说，上面有些内容听起来可能有点熟悉，因为存在一个企业版 recorded query（ERQ）功能，可以记录有限的一批查询。不过，Grafana 托管的 recording rule 相比 ERQ 有几项优势：

- 它们是开源的，所有 Grafana 用户都能用。
- 它们与 Grafana Alerting 引擎完全集成，意味着更容易管理和运维，也能在 Grafana Alerting UI 中配置。
- 它们可以与 Grafana 告警规则混合、并一起管理。
- 它们可以用 Grafana Alerting 的同一套 provisioning 机制以代码方式供给。
- 访问可通过 RBAC 控制。
- 它们在单机和高可用（HA）的 Grafana 部署上都能工作。

目前我们计划保持 ERQ 原样，但希望你试试 Grafana 托管的 recording rule 作为替代。我们计划未来把 ERQ 剩余的好处带给 recording rule，包括可按规则配置的 Prometheus 目标和从 dashboard 一键创建。

最终，我们希望 Grafana 托管的 recording rule 成为 ERQ 的超集，那时我们会构建两者之间的自动化迁移路径，最终废弃 ERQ。目前这一计划还没有确定日期。

## recording rule 接下来会怎样？

未来，我们希望为这个强大的新功能带来若干改进：

- 按规则可配置的目标数据源，让你可以同时使用多个 Prometheus 目标，并通过 Grafana UI 把它们作为数据源管理，而不是配置项。
- 规则组内规则的顺序求值，让你能以确定性、强一致的方式混合使用 recording rule 与告警规则，并与 Prometheus 的规则更紧密对齐。

此外，把这个功能纳入 Grafana Alerting 这个大伞之下，意味着 recording rule 也继承了[你已经从 Grafana Alerting 享受到的那些改进](https://grafana.com/blog/2023/03/06/grafana-alerting-12-ways-we-made-creating-and-managing-alerts-easier-than-ever/?pg=grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules&plcmt=in-text)。

## 了解更多 Grafana Alerting

如果你想了解更多，请查阅 [Grafana Alerting 文档](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt)，或[观看 GrafanaCON 2024 上关于 Grafana Alerting 演进的分享](https://www.youtube.com/watch?v=7z5FwdfL7v4)。

如果你想对新 recording rule 提供反馈，或者只是想为 Grafana Alerting 提一个新功能需求，请告诉我们！你可以在 [Grafana GitHub 仓库](https://github.com/grafana/grafana)开 issue，或在 [Grafana Labs 社区 Slack](https://slack.grafana.com/?pg=grafana-alerting-save-time-and-effort-with-grafana-managed-recording-rules&plcmt=in-text)的 [#alerting 频道](https://grafana.slack.com/archives/C043CEX9MBK)提问。

> 💡 **译注**：Prometheus 生态里 recording rule 的核心价值是「把查询成本从读时搬到写时」：原来是 N 个 dashboard × 每次刷新各执行一遍昂贵查询，现在变成后台每分钟执行一次、结果落成普通时序。文中特别提到「记录序列继承原查询的标签」和「`namespace=~"..."` 这个匹配器两者都适用」，这点很关键——它意味着你切换 dashboard 到记录序列时，过滤、分组、关联逻辑都不用改，只换指标名。另外「采样滞后」不是 bug：recording rule 是周期性求值的，它与浏览器即时查询的时间点天然错位，高方差数据上会明显，所以文中建议提高求值间隔。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手 metrics、logs、traces 和 dashboard 的最简单方式。我们提供慷慨的永久免费层和面向各种用例的套餐。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 自 Grafana 9 中改版以来，Grafana Alerting 一直在稳定增长和被采用
- 如果你想了解更多，请查阅 Grafana Alerting 文档，或观看 GrafanaCON 2024 上关于 Grafana Alerting 演进的分享
- 最终，我们希望 Grafana 托管的 recording rule 成为 ERQ 的超集，那时我们会构建两者之间的自动化迁移路径，最终废弃 ERQ

**行文脉络**

- 什么是 recording rule？
- 我还能用 recording rule 做什么？
- 如何开始？
- 那企业版 recorded query 呢？
- recording rule 接下来会怎样？
- 了解更多 Grafana Alerting

*（本段由正文结构与核心要点自动整理。）*
