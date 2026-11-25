# 如何在 Grafana Cloud 中构建自动修复工作流

> 原文标题：How to build automatic remediation workflows in Grafana Cloud
> 原文链接：https://grafana.com/blog/how-to-build-automatic-remediation-workflows-in-grafana-cloud/
> 发布日期：2024-10-01

---


## 核心要点

- 1. 接下来，你要定义一条 escalation chain
- 自动修复工作流是一项强大的技术：通过自动化重复任务、缩短解决时间、减少人为错误，降低工程师压力并提高可靠性
- 遇到网络错误时自动改道流量。 自动修复可以迅速识别网络错误，并把流量改道到备用路径或服务器，保障连通性不中断、减少服务受损
- 遇到应用错误时自动回滚部署。 如果部署之后出现应用错误，自动修复可以自动回滚到稳定版本，避免大范围故障、维持服务可靠性
- 在资源耗尽之前补充资源。 自动修复可以基于使用模式与预测的需求峰值，提前增加资源分配，确保即便在高活跃时段也能平稳运行

## 导读

事故发生时，工程师必须立刻行动，让系统恢复到最佳性能。然而，有无数挑战会妨碍他们快速解决问题。（全文分 4 个小节展开。）

---

设想这样一个场景：一支 DevOps 工程师团队管理着一个基于云的电商平台，在购物旺季偶尔会遭遇流量高峰。在某次大型促销活动中，团队注意到几台关键应用服务器的 CPU 使用率急剧上升。尽管他们尽力手动扩容，服务器仍然难以应对流量激增，导致用户端出现明显变慢，营收损失风险上升。

在这类场景中，采取更主动的方式来提升韧性与可靠性会很有帮助。例如，如果团队此前为高 CPU 使用率设置了自动修复触发，系统本来会自动增加应用服务器实例数并重新分配入站流量，全程无需人工介入。

但别把「没有人工介入」误解为「团队里不需要人」。它只是减少了步骤、进而减少了苦力活，帮助你的工程师确保组织系统保持健康可靠。下面我们进一步看看，你的团队可以如何以及何时实施自动修复，从而借助 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 与 [Grafana IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 更快响应事故。

## 自动修复的常见用例有哪些？

自动修复在许多用例中都有帮助，以下是我们看到用户成功落地的主要几类：

- **在资源耗尽之前补充资源。** 自动修复可以基于使用模式与预测的需求峰值，提前增加资源分配，确保即便在高活跃时段也能平稳运行。
- **自动重启失败的服务。** 服务失败时，自动修复可以自动检测并重启受影响的服务，缩短停机时间并维持系统可用性。
- **遇到网络错误时自动改道流量。** 自动修复可以迅速识别网络错误，并把流量改道到备用路径或服务器，保障连通性不中断、减少服务受损。
- **遇到应用错误时自动回滚部署。** 如果部署之后出现应用错误，自动修复可以自动回滚到稳定版本，避免大范围故障、维持服务可靠性。

## 什么时候该开始用 Grafana Cloud 构建自动修复工作流？

在事故复盘时，向你的团队提出以下问题：

- 如果我们能（在无人工介入的情况下）响应得更快，是否本来可以避免这次事故？
- 要实现这一点，需要自动化哪些步骤？
- 这可能带来什么负面影响？会不会引发其他问题？

当你找到低风险、能通过自动化快速轻松解决问题的方式时，鼓励团队去试验，看看下次是否能帮助更快地解决问题。

## 如何在 Grafana Cloud 中开始使用自动修复

要在 Grafana Cloud 中实施自动修复工作流，关键要用到的是 Grafana OnCall 的 escalation chain。[Grafana OnCall](https://grafana.com/products/cloud/oncall/?pg=blog&plcmt=body-txt) 是 Grafana IRM 的一部分，两者都包含在 Grafana Cloud 中且不额外收费。按下面的步骤开始。或者，如果你是 Grafana OnCall 新手、想要一份基础回顾，[可以先从这里开始](https://grafana.com/docs/oncall/latest/set-up/get-started/?pg=blog&plcmt=body-txt)。

1. 首先[配置一个 outgoing webhook](https://grafana.com/docs/grafana-cloud/alerting-and-irm/oncall/configure/integrations/outgoing-webhooks/?pg=blog&plcmt=body-txt)，指向你想触发自动修复的系统（例如 GitHub Actions、IaC 工具链）。

在我们的示例中，我们会配置一个 advanced outgoing webhook，用来触发一个 GitHub Action。

1. 接下来，你要[定义一条 escalation chain](https://grafana.com/docs/grafana-cloud/alerting-and-irm/alerting/configure-notifications/manage-contact-points/integrations/webhook-notifier/?pg=blog&plcmt=body-txt)。

在 escalation chain 中，选择 **Trigger webhook**，然后选择你先前配置的 webhook。

1. 然后，定义一条匹配你希望触发自动修复的条件的 route，并配置它去触发你之前建好的 escalation chain。

从作为告警来源的集成开始，添加一条新 route。在我们的示例中，我们用下面的 routing 模板来触发自动修复：

```
{{ payload.commonLabels.app == "ecommerce" and payload.commonLabels.database == "orders-postgres" and payload.commonLabels.issue == "database-almost-full" and payload.commonLabels.automate == "yes"  }}
```

1. 最后，我们配置工作流通过 Slack 通知我们，并触发自动修复的 escalation chain。

下图示意从告警到自动修复的完整链路：

```
   指标/日志触发告警
        │
        ▼
  ┌───────────────┐   route 匹配（模板判断 label）
  │ Grafana       │──────────────────────────────┐
  │ Alerting      │                              │
  └───────────────┘                              ▼
                                        ┌──────────────────┐
                                        │ Grafana OnCall   │
                                        │ escalation chain │
                                        └────────┬─────────┘
                          ┌──────────────────────┼──────────────────────┐
                          ▼                      ▼                      ▼
                  ┌───────────────┐     ┌─────────────────┐    ┌──────────────┐
                  │ Slack 通知人  │     │ Trigger webhook │    │ 其他 escalation│
                  │ （人工兜底）   │     │ → GitHub Action │    │ 步骤          │
                  └───────────────┘     └────────┬────────┘    └──────────────┘
                                                 ▼
                                        ┌──────────────────┐
                                        │ 自动执行修复动作  │
                                        │ 扩容 / 重启 / 回滚│
                                        └──────────────────┘
```

> 💡 **译注**：这里的 escalation chain 本质是一条「按顺序执行的响应流水线」，每一步可以是通知值班人、等若干分钟、或调用 webhook。把 webhook 步骤放在人工通知之前，就是「先自动尝试修复、失败或超时再叫人」；放在之后则是「人确认后再执行」。实践中建议让自动步骤可回滚，并在同一 route 上保留人工确认分支，避免自动化在误报时放大故障。

## 今天就开始实施自动修复

自动修复工作流是一项强大的技术：通过自动化重复任务、缩短解决时间、减少人为错误，降低工程师压力并提高可靠性。由于 Grafana IRM 与 Grafana Cloud 高度可组合，你的工程师可以发挥创意，用契合团队工作方式的工具与上下文搭建自动化。准备好今天就构建自动修复了吗？

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)* *是上手指标、日志、trace、仪表盘等最简单的方式。我们提供慷慨的永久免费额度，以及适合各种用例的方案。* *[立即免费注册](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)**！*

---

## 总结

**关键结论**

- 1. 接下来，你要定义一条 escalation chain
- 自动修复工作流是一项强大的技术：通过自动化重复任务、缩短解决时间、减少人为错误，降低工程师压力并提高可靠性
- 遇到网络错误时自动改道流量。 自动修复可以迅速识别网络错误，并把流量改道到备用路径或服务器，保障连通性不中断、减少服务受损

**行文脉络**

- 自动修复的常见用例有哪些？
- 什么时候该开始用 Grafana Cloud 构建自动修复工作流？
- 如何在 Grafana Cloud 中开始使用自动修复
- 今天就开始实施自动修复

*（本段由正文结构与核心要点自动整理。）*
