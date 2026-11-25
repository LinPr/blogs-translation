# Grafana OnCall：用全新的双向 ServiceNow 集成打造无缝告警流

> 原文标题：Grafana OnCall: Use the new bi-directional ServiceNow integration for seamless alert flows
> 原文链接：https://grafana.com/blog/grafana-oncall-use-the-new-bi-directional-servicenow-integration-for-seamless-alert-flows/
> 发布日期：2024-05-29

---


## 核心要点

- 用得好的话这非常强大，但如果你的值班服务无法提供同样的能力，也可能受限
- 有了这个新集成，你就能基于这些工具产生的告警在 ServiceNow 中创建 incident，在整个监控生态中复用统一配置
- 在管理可能影响服务与客户的事故时，每一刻都很关键
- 因此我们很高兴介绍 Grafana OnCall 与 ServiceNow 之间全新的双向集成——ServiceNow 是许多大型组织依赖的事故管理平台
- 这个新功能现已在 Grafana Cloud 中可用：告警从 Grafana OnCall 流入 ServiceNow，反之亦然，从而帮助事故状态保持同步，让所有人都在同一页上

## 导读

在管理可能影响服务与客户的事故时，每一刻都很关键。因此我们很高兴介绍 [Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 与 ServiceNow 之间全新的双向集成——ServiceNow 是许多大型组织依赖的事故管理平台。（全文分 5 个小节展开。）

---

这个新功能现已在 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 中可用：告警从 Grafana OnCall 流入 ServiceNow，反之亦然，从而帮助事故状态保持同步，让所有人都在同一页上。这个强大的集成是可配置的，无论你是在调整 ServiceNow 凭据还是微调告警行为，都在一处完成必要的修改。

下面就来走一遍这个新功能，以及你如何用它构建更连贯的事故响应流程。

## 把 ServiceNow incident 路由到 Grafana OnCall

借助这个新集成，在 ServiceNow 中创建的 incident 能自动在 Grafana OnCall 中生成对应的 alert group。举例来说，假设你想在 ServiceNow 中创建这样一个 incident；一旦你在 ServiceNow 中触发该 incident，Grafana OnCall 就会自动创建对应的 alert group。

这些 alert group 会通过 Grafana OnCall 的标准机制（如 route、escalation chain 与 on-call schedule）被智能路由，确保正确的个人与团队能及时收到告警。下面是一个基于 ServiceNow 中 incident 的 assignment group 进行路由配置的示例：如图所示，分配给「Customer Support」组的 incident 会触发相应的 escalation chain；同样地，标记为「Infrastructure」与「Software」的 incident 会分别路由到各自的 escalation chain。

这个集成可以按需定制，因此你可以基于 service、category、priority 等各种 incident 属性来路由告警。

下图示意双向同步中「ServiceNow → OnCall」这个方向：

```
  ┌──────────────────────────┐
  │ ServiceNow               │
  │  ┌────────────────────┐  │
  │  │ 创建 incident      │  │
  │  │ assignment_group:  │  │
  │  │  Customer Support  │  │
  │  │  Infrastructure    │  │
  │  │  Software          │  │
  │  └─────────┬──────────┘  │
  └────────────┼─────────────┘
               │ 集成拉取/接收
               ▼
  ┌──────────────────────────┐
  │ Grafana OnCall           │
  │  ┌────────────────────┐  │
  │  │ 生成 alert group   │  │
  │  └─────────┬──────────┘  │
  │            ▼             │
  │  route → escalation 链   │
  │       → on-call schedule │
  │            ▼             │
  │  通知当班的个人 / 团队   │
  └──────────────────────────┘
```

## 同步 incident 状态

ServiceNow 很灵活，这个集成也一样。例如，你的 ServiceNow 实例中可能有自定义的 incident 状态。用得好的话这非常强大，但如果你的值班服务无法提供同样的能力，也可能受限。因此我们确保你可以通过这个集成，把 ServiceNow 中的任意状态映射回 Grafana OnCall。

在 Grafana OnCall 中配置这项同步很直接，能确保你的团队始终掌握最新的 incident 状态信息。

## 在 ServiceNow 中创建 incident

设想你在可观测性框架中已经在使用 Alertmanager、[Grafana Alerting](https://grafana.com/products/cloud/alerting/?pg=blog&plcmt=body-txt)、Amazon SNS、自定义 webhook，或 [Grafana OnCall 支持的任何其他集成](https://grafana.com/docs/oncall/latest/integrations/?pg=blog&plcmt=body-txt#list-of-available-integrations)。有了这个新集成，你就能基于这些工具产生的告警在 ServiceNow 中创建 incident，在整个监控生态中复用统一配置。

这个能力确保无论告警源自哪里，你的事故管理都是集中且一致的。

## 定制这个集成

默认情况下，常见的 Grafana OnCall 事件也会反映到 ServiceNow 中，例如 alert group 被创建、被 acknowledge 或被 resolve。但我们知道每个团队都不一样，因此我们确保你可以调整这个集成以适配你的工作方式。

想在 incident 中加入更多信息，或根据当前发生的事调整告警处理方式？你可以编辑该集成的 outgoing webhook 来轻松改变其行为。

借助 Grafana OnCall 的 [outgoing webhook](https://grafana.com/docs/oncall/latest/configure/outgoing-webhooks/?pg=blog&plcmt=body-txt)，配合强大的模板引擎，你有很大的定制空间。举例来说，假设某个 Grafana OnCall alert group 被 silence 时你不想在 ServiceNow 中做任何操作，因为这不在你的常规事故响应流程里——那就直接删掉「Silenced」那个 webhook，就完事了。

下图示意双向同步的两个方向与可裁剪的事件：

```
  ┌───────────────┐                        ┌───────────────┐
  │ ServiceNow    │  ① incident 创建       │ Grafana OnCall│
  │               │───────────────────────▶│               │
  │               │                        │  • Created    │
  │               │  ② 状态变更（可映射）  │  • Acknowledged
  │               │◀───────────────────────│  • Resolved   │
  │               │                        │  • Silenced   │
  └───────────────┘                        └───────────────┘

  每个事件对应一个 outgoing webhook
  → 不想要的行为（如 Silenced）直接删掉对应 webhook
```

## 进一步了解 Grafana OnCall

更多细节请前往[我们的文档](https://grafana.com/docs/oncall/latest/integrations/servicenow/?pg=blog&plcmt=body-txt)，并开始把 ServiceNow 集成进你的 Grafana OnCall 配置。也可以看看近期几篇 Grafana OnCall 博客，了解我们为支持[大规模运营的组织](https://grafana.com/blog/2023/09/18/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/?pg=grafana-oncall-use-the-new-bi-directional-servicenow-integration-for-seamless-alert-flows&plcmt=in-text)、[与 Grafana Cloud 其余部分更紧密集成](https://grafana.com/blog/2024/03/29/a-better-grafana-oncall-seamless-workflows-with-the-rest-of-grafana-cloud/?pg=grafana-oncall-use-the-new-bi-directional-servicenow-integration-for-seamless-alert-flows&plcmt=in-text)，以及回应一些[呼声最高的功能请求](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=grafana-oncall-use-the-new-bi-directional-servicenow-integration-for-seamless-alert-flows&plcmt=in-text)所做的最新改进。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)**是上手指标、日志、trace、仪表盘等能力最简单的方式。我们提供慷慨的永久免费额度和适配各种用例的方案。**[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

> 💡 **译注**：双向同步的难点从来不是「推」或「拉」，而是「回环」与「状态模型不匹配」。ServiceNow 的 incident state 是面向 ITIL 流程的自定义枚举，OnCall 的 alert group 状态则是 Created / Acknowledged / Resolved / Silenced 这一套面向值班的值；必须在两侧各建一张显式映射表，并在同步时用「源头标记」避免 A 改 B、B 又改回 A 的无限循环。

---

## 总结

**关键结论**

- 用得好的话这非常强大，但如果你的值班服务无法提供同样的能力，也可能受限
- 有了这个新集成，你就能基于这些工具产生的告警在 ServiceNow 中创建 incident，在整个监控生态中复用统一配置
- 在管理可能影响服务与客户的事故时，每一刻都很关键

**行文脉络**

- 把 ServiceNow incident 路由到 Grafana OnCall
- 同步 incident 状态
- 在 ServiceNow 中创建 incident
- 定制这个集成
- 进一步了解 Grafana OnCall

*（本段由正文结构与核心要点自动整理。）*
