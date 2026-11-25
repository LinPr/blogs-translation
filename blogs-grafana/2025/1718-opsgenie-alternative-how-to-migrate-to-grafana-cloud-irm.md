# Opsgenie 替代方案：如何迁移到 Grafana Cloud IRM

> 原文标题：Opsgenie alternative: How to migrate to Grafana Cloud IRM
> 原文链接：https://grafana.com/blog/opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm/
> 发布日期：2025-04-11

---


## 核心要点

- 今年早些时候，Atlassian 宣布将在 2025 年 6 月停止 Opsgenie 的新售，随后在 2027 年 4 月结束对这个值班管理平台的支持
- 2. 构建 docker 镜像：docker build -t oncall-migrator
- 3. 在 Grafana 实例的 IRM 插件内，从 Settings 页面获取 Grafana Service Account token 与你的 OnCall API URL
- On-Call（原 VictorOps）迁出的组织提供了迁移工具——而且我们已正式增加了对 Opsgenie 迁移的支持
- 为帮助引导这些工作，我们提供了若干 IRM 迁移工具，让你能更无缝地离开这些遗留方案，开始使用 Grafana Cloud IRM

## 导读

近几年，我们看到许多组织从遗留的事故响应工具迁移到 [Grafana Cloud IRM](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text)——这是我们托管在 Grafana Cloud 上的统一事故响应与值班管理应用——因为它们希望提升可靠性、降低成本并整合工具链。（全文分 2 个小节展开。）

---

为帮助引导这些工作，我们提供了若干 [IRM 迁移工具](https://github.com/grafana/oncall/tree/dev/tools/migrators)，让你能更无缝地离开这些遗留方案，开始使用 Grafana Cloud IRM。我们已经为从 PagerDuty 与 Splunk On-Call（原 VictorOps）迁出的组织提供了迁移工具——而且我们已正式[增加了对 Opsgenie 迁移的支持](https://github.com/grafana/oncall/tree/dev/tools/migrators#opsgenie-2)。

继续读下去，了解更多关于我们 Opsgenie 迁移工具的信息，以及我们为改善 Grafana Cloud IRM 用户体验而做的一些近期更新。

## 介绍 Opsgenie 迁移工具：更轻松地转向 Grafana Cloud IRM

今年早些时候，[Atlassian 宣布](https://www.atlassian.com/blog/announcements/evolution-of-it-operations)将在 2025 年 6 月停止 Opsgenie 的新售，随后在 2027 年 4 月结束对这个值班管理平台的支持。Opsgenie 的能力将在其它 Atlassian 产品中提供，这需要迁移，并且在某些情况下会带来定价变化。

作为替代方案，我们建议你考虑把 Grafana Cloud IRM 作为下一款值班与事故响应工具。

我们的自助迁移工具（包括面向 Opsgenie 用户的新工具）对于那些希望按自己时间线与需求量身定制迁移过程的组织来说是很不错的选择。（顺便说一句，我们也提供了[其它 IRM 迁移方式](https://grafana.com/blog/2025/01/28/how-to-migrate-to-grafana-irm-find-the-right-path-for-your-organization/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text)以适配你的用例。）

新的 Opsgenie 迁移工具帮你把以下资源迁移到 Grafana Cloud IRM 中的 OnCall：

- 用户通知规则
- 值班排班（包括轮转与覆盖）
- 升级策略（escalation policy）
- 集成

*注意：这些 Opsgenie 资源存在一些限制。例如，并非所有类型的集成或升级策略规则都受支持。想了解更多，请查看[我们的文档](https://github.com/grafana/oncall/tree/dev/tools/migrators#opsgenie-2)。*

### 如何开始使用 Opsgenie 迁移工具

要开始使用 Opsgenie 迁移工具，可以按这些基本步骤操作：

1. 确保已安装并运行 docker。
2. 构建 docker 镜像：`docker build -t oncall-migrator`。
3. 在 Grafana 实例的 IRM 插件内，从 **Settings** 页面获取 Grafana Service Account token 与你的 OnCall API URL。
4. 满足[我们的文档](https://github.com/grafana/oncall/tree/dev/tools/migrators#prerequisites-2)中列出的其它前置条件。
5. 运行[迁移计划（migration plan）](https://github.com/grafana/oncall/tree/dev/tools/migrators#migration-plan)。
6. 当你对迁移计划的结果满意后，以[迁移模式](https://github.com/grafana/oncall/tree/dev/tools/migrators#migration)运行该工具。你可以通过一些 `OPSGENIE_FILTER_*` [配置项](https://github.com/grafana/oncall/tree/dev/tools/migrators#configuration-2)自定义具体迁移哪些内容。

关于安装与迁移流程的更多信息，请参阅我们的 [Opsgenie 迁移文档](https://github.com/grafana/oncall/tree/dev/tools/migrators#opsgenie-2)。关于迁移到 Grafana Cloud IRM 的整体情况，请查看[这篇博客](https://grafana.com/blog/2025/01/28/how-to-migrate-to-grafana-irm-find-the-right-path-for-your-organization/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text)。

## 细看新的统一 Grafana Cloud IRM 应用

如果你正在迁移到 Grafana Cloud IRM，好消息是：有很多值得兴奋的地方。

我们最近把 OnCall 与 Incident [合并为统一的 Grafana Cloud IRM 应用](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text)，以获得更一致、更快速的事故响应与管理流程。该应用提供新的统一首页，把告警组与事故合并到单一整合视图中。

"我对[统一的 Grafana Cloud IRM 应用]非常兴奋，因为现在我们系统里有几十万条告警在流转，其中相当一部分是噪音，"The Trade Desk 可观测性负责人 Paul Givens 在上个月的 [ObservabilityCON on the Road](https://grafana.com/events/observabilitycon-on-the-road/2025/chicago/optimizing-observability-at-scale-thetradedesk-adaptive-metrics-journey/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text) 上说。"我希望我们能更接近'每条告警都是事故'的系统，而把工具放在一起、在同一个应用里，会帮我们更快实现这个转变。"

![](https://grafana.com/media/blog/2025/04/opsgenie-migration/opsgenie-migration-1.png?width=1024&height=537&encoding=webp%3Aquality(90)%2F&w=3840&q=75)

这为在 OnCall 与 Incident 中提供诸如单一 webhook 系统与单一集成等能力、从而实现更一致的用户体验打下了基础。最终，这套统一的 IRM 方案让你能把事故响应与管理的核心组件与 Grafana Cloud 可观测性栈放在一起做整合、定制与自动化，从而获得更快的响应时间。

想了解全部细节，请查看[这篇博客](https://grafana.com/blog/2025/03/11/oncall-management-incident-response-grafana-cloud-irm/?pg=opsgenie-alternative-how-to-migrate-to-grafana-cloud-irm&plcmt=in-text)。如果你对新应用或迁移到 Grafana Cloud IRM 有任何疑问，也可以在 Grafana Labs Community Slack 的新 [#grafana-irm 频道](https://grafana.slack.com/archives/C08GTBY3MNX)联系我们，或联系你的客户经理。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手事故响应与管理最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。*[*立即免费注册*](https://grafana.com/auth/sign-up/create-user?pg=blog&redirectPath=irm&plcmt=in-text)*！*

---

下图示意 Opsgenie → Grafana Cloud IRM 的迁移路径与资产映射：

```
   Opsgenie                             迁移工具（docker）          Grafana Cloud IRM
 ┌────────────────────┐              ┌──────────────────────┐    ┌────────────────────┐
 │ 用户通知规则       │──┐           │ 1. 构建镜像          │    │ OnCall             │
 │ 值班排班+轮转/覆盖 │──┤  export   │ 2. Service Account   │    │  · 通知规则        │
 │ 升级策略           │──┼──────────▶│    token + API URL   │───▶│  · 排班+override   │
 │ 集成               │──┘           │ 3. migration plan    │    │  · 升级策略        │
 └────────────────────┘   （部分    │    （演练，不落库）  │    │  · 集成            │
                            类型不   │ 4. migrate 模式      │    ├────────────────────┤
                            支持）   │    OPSGENIE_FILTER_* │    │ Incident（已合并） │
                                     └──────────────────────┘    │  · 统一首页        │
                                                                 │  · 统一 webhook    │
                                                                 └────────────────────┘
```

> 💡 **译注**：迁移工具把流程拆成 **migration plan** 与 **migration** 两个阶段，这是数据迁移的常见安全设计：plan 阶段只做读取与模拟，输出"将会创建/跳过哪些对象"的报告而不写入任何数据；确认无误后再用 migrate 模式真正落库。对值班排班这类"错了就会漏掉半夜告警"的对象来说，先演练几乎是必须的。

> 💡 **译注**：**升级策略（escalation policy）** 定义了"告警在多久没人确认后，该通知下一级谁"。它是值班体系里最容易在迁移中出问题的部分，因为它同时依赖"谁在值班"（schedule）、"怎么通知"（notification rule）与"多久超时"（escalation chain 的 delay），三者任一映射不准都会改变实际响应行为。这也是文中特别提醒"并非所有规则类型都受支持"的原因。

---

## 总结

**关键结论**

- 今年早些时候，Atlassian 宣布将在 2025 年 6 月停止 Opsgenie 的新售，随后在 2027 年 4 月结束对这个值班管理平台的支持
- 2. 构建 docker 镜像：docker build -t oncall-migrator
- 3. 在 Grafana 实例的 IRM 插件内，从 Settings 页面获取 Grafana Service Account token 与你的 OnCall API URL

**行文脉络**

- 介绍 Opsgenie 迁移工具：更轻松地转向 Grafana Cloud IRM
- 细看新的统一 Grafana Cloud IRM 应用

*（本段由正文结构与核心要点自动整理。）*
