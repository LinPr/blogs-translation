# 更好的 Grafana OnCall：为规模化用户交付功能

> 原文标题：A better Grafana OnCall: Delivering on features for users at scale
> 原文链接：https://grafana.com/blog/a-better-grafana-oncall-delivering-on-features-for-users-at-scale/
> 发布日期：2023-09-19

---


## 核心要点

- %3Aquality(90)%2F&w=3840&q=75)
- 在实际迁移之前，工具会提供关于计划迁移内容的简明报告，周到地说明将迁移什么、如何迁移
- 无论是大规模运行、执行巨型迁移、跨数十个团队协作，还是应对严苛的安全要求，这些组织里的工程师面临的障碍往往与小型公司和初创公司中的同行不同
- 交付一系列关键功能，帮助他们在大规模场景下采用 Grafana OnCall
- 这带来的是安心：你既能降低误配置的风险，又能通过更细粒度的访问控制让团队成员完成核心工作

## 导读

企业级 IT 完全是另一种物种。无论是大规模运行、执行巨型迁移、跨数十个团队协作，还是应对严苛的安全要求，这些组织里的工程师面临的障碍往往与小型公司和初创公司中的同行不同。（全文分 6 个小节展开。）

---

企业需要能够满足这些不同诉求的工具与功能，在事故响应管理（IRM）领域尤其如此。想想这其中的后勤复杂度：你正在值班，收到一条关于某起事故的告警 —— 但它属于哪个团队？谁有权限去那些系统里做变更？如果没有合适的工具和流程，这类分析会变成彻头彻尾的噩梦。

我们一直在与大型客户紧密合作，交付一系列关键功能，帮助他们在大规模场景下采用 [Grafana OnCall](https://grafana.com/products/cloud/oncall?pg=blog&plcmt=body-txt)。本文是关于[近期改进](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)系列文章的延续，将聚焦我们为支撑规模化用户所做的on-call 管理能力建设。

## RBAC

借助 Grafana OnCall 的[基于角色的访问控制](https://grafana.com/docs/grafana/latest/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/?pg=blog&plcmt=body-txt#grafana-oncall-roles-beta)（RBAC），你可以控制诸如「谁能编辑某个排班、某个集成、某条升级链」这样的权限。这带来的是安心：你既能降低误配置的风险，又能通过更细粒度的访问控制让团队成员完成核心工作。

%3Aquality(90)%2F&w=3840&q=75)

## Grafana OnCall 内的跨团队链接

Grafana OnCall 把「团队」（teams）当作关键的组织单元。例如，告警、集成、升级链的配置都以团队为作用域。然而，更大型的客户对这种模型感到不满，因为他们无法在不同团队的排班、升级链等对象之间建立链接。

因此，我们最近加入了在 UI 各处轻松链接不同团队对象的能力。这是一种灵活得多的方式，解决了常见场景：你希望把升级自动转到不属于你的团队。举例来说，假设你在 App 团队，而有一个 SRE 团队负责管理应用运行所依赖的基础设施。这种情况下，你显然希望把与该 Kubernetes 集群相关的告警也纳入 SRE 团队。现在，即使他们在 OnCall 中有自己团队视图中管理的独立排班，你也可以在自己的升级链里直接选中它，轻松搭出跨团队升级链。

%3Aquality(90)%2F&w=3840&q=75)

## PagerDuty 迁移工具

对于从 PagerDuty 转向 Grafana OnCall 的客户，我们尽量让这个切换无痛。我们的[迁移工具](https://github.com/grafana/oncall/tree/dev/tools/migrators)可以自动迁移用户通知规则、值班排班、升级策略以及服务（集成）。

在实际迁移之前，工具会提供关于计划迁移内容的简明报告，周到地说明将迁移什么、如何迁移。自今年早些时候推出以来，我们已成功迁移了多家大型组织，并在每次迁移中持续改进这个工具。

%3Aquality(90)%2F&w=3840&q=75)

## Grafana OnCall Insights 日志与指标

日志和指标是可靠可观测性策略的组成部分，而 Grafana OnCall Insights Logs 与 Grafana OnCall Insights Metrics 为你提供为 IRM 量身定制的[预定义参数](https://grafana.com/docs/oncall/latest/insights-and-metrics/?pg=blog&plcmt=body-txt)，用来跟踪 telemetry 数据。

### 指标

Grafana OnCall Insights Metrics 帮你理解整个 on-call 与告警体系里正在发生什么 —— 这对管理值班负载、改善整体 on-call 文化的组织来说很重要。

Grafana Cloud 用户无需任何配置即可自动使用。你可以用这份看板回答诸如「Grafana OnCall 中最近的告警量是多少？」或「对某个告警组采取行动的平均时间（MTTA）是多少？」之类的问题。你也可以轻松筛选到特定团队或特定告警集成。

%3Aquality(90)%2F&w=3840&q=75)

### 日志

借助 Grafana OnCall Insights Logs，你可以轻松找到与用户操作相关事件的日志，这对审计用途非常有用，例如当你需要知道排班是否被改动过。自动创建的日志事件包括用户更新资源时的记录，例如：

- Grafana OnCall 中排班的变更
- 某个 OnCall 集成的维护模式开始与结束时间
- ChatOps 集成的变更

*请注意：此功能目前仅在 Grafana Cloud 中提供。*

%3Aquality(90)%2F&w=3840&q=75)

## 高级 webhook 功能，包括便捷的 ServiceNow 集成

我们提升了 inbound 与 outbound webhook 的灵活性，让企业可以把 OnCall 与既有工具链深度集成。这包括新增更细粒度的事件来触发 webhook，例如你现在可以在告警组被确认（acknowledged）、解决（resolved）或静默（silenced）时触发 webhook。

我们还为 outgoing webhook 的 payload 增加了更多字段与元数据。这简化了与 ServiceNow 这类常见工单与工作流平台的集成，而 ServiceNow 是大多数企业的关键软件。

现在，Grafana OnCall 可以通过 outgoing webhook 直接在 ServiceNow 中自动创建、分派和解决事故。查看[这份指南](https://grafana.com/docs/oncall/latest/outgoing-webhooks/?pg=blog&plcmt=body-txt)，其中给出了常见场景的 webhook 配置示例，以及在 ServiceNow 中为 Grafana OnCall 配置专用用户的方法。

下图示意告警在跨团队与外部系统间的流转：

```
   Grafana OnCall
   ┌────────────────────────────────────────────────────┐
   │  Team A（App）                                     │
   │   └─ escalation chain ──┐                          │
   │                         │ 跨团队链接               │
   │  Team B（SRE）         ▼                          │
   │   └─ schedule ◀─────────┘                          │
   │                                                    │
   │  outbound webhook ─────▶ ServiceNow（建单/派单）   │
   │  Insights Logs/Metrics ─▶ 审计与容量分析            │
   └────────────────────────────────────────────────────┘
```

跨团队链接解决「升级到谁的排班」，outgoing webhook 解决「事故同步到工单系统」，两者合起来才是企业级值班的完整闭环。

## 进一步了解 Grafana OnCall

以上只是 Grafana OnCall 近期发布的一部分。也看看我们[另一篇近期文章](https://grafana.com/blog/2023/08/31/a-better-grafana-oncall-web-based-scheduling-mobile-app-email-support/?pg=blog&plcmt=body-txt)，介绍了基于 Web 的排班、移动 App 与邮件支持。

Grafana OnCall 现在是我们更完整的 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=a-better-grafana-oncall-delivering-on-features-for-users-at-scale&plcmt=in-text) 产品的一部分，后者还包含 Grafana Incident。更多信息请查阅我们的文档，也可以观看这场[网络研讨会](https://grafana.com/go/webinar/getting-started-with-grafana-incident-response-and-management-irm-and-slo/?pg=blog&plcmt=body-txt)，了解 OnCall 与更完整的 Grafana IRM 产品。

> 💡 **译注**：Grafana OnCall 本身是开源项目，可自托管；但文中标注「仅在 Grafana Cloud 提供」的功能（如 Insights Logs）依赖 Cloud 侧的托管存储与检索能力，自托管版没有等价实现。做选型时要区分「OSS 能跑」与「功能齐全」这两件事。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手 metrics、logs、traces 与看板最省事的方式。我们最近为慷慨的永久免费版增加了新功能，包括三个用户可使用全部 Enterprise 插件，并且有针对各种场景的套餐。[现在就免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)！*

---

## 总结

**关键结论**

- %3Aquality(90)%2F&w=3840&q=75)
- 在实际迁移之前，工具会提供关于计划迁移内容的简明报告，周到地说明将迁移什么、如何迁移
- 无论是大规模运行、执行巨型迁移、跨数十个团队协作，还是应对严苛的安全要求，这些组织里的工程师面临的障碍往往与小型公司和初创公司中的同行不同

**行文脉络**

- RBAC
- Grafana OnCall 内的跨团队链接
- PagerDuty 迁移工具
- Grafana OnCall Insights 日志与指标
- 高级 webhook 功能，包括便捷的 ServiceNow 集成
- 进一步了解 Grafana OnCall

*（本段由正文结构与核心要点自动整理。）*
