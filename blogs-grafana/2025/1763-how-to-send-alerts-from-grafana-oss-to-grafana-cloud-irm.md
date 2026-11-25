# 如何把 Grafana OSS 的告警发送到 Grafana Cloud IRM

> 原文标题：How to send alerts from Grafana OSS to Grafana Cloud IRM
> 原文链接：https://grafana.com/blog/how-to-send-alerts-from-grafana-oss-to-grafana-cloud-irm/
> 发布日期：2025-06-04

---


## 核心要点

- 例如，心跳期望每 10 分钟收到一条告警，那么你就创建一条"假"告警，每 5 分钟触发一次来满足这项检查
- 2. 设置预期接收告警的频率（例如每 5 或 10 分钟一次）
- 1. 在你的 Grafana Cloud IRM 实例中，建立一个 Alertmanager 集成来接收告警
- 2. 在你自托管的 Grafana Alerting 实例中，建立一个指向该 IRM 集成端点的 webhook 联系点
- 1. 在告警规则配置中直接选择 IRM webhook 联系点

## 导读

三月，我们宣布 [Grafana OnCall (OSS) 已进入维护模式](https://grafana.com/blog/2025/03/11/grafana-oncall-maintenance-mode/?pg=how-to-send-alerts-from-grafana-oss-to-grafana-cloud-irm&plcmt=in-text)。不过，OnCall 的开发在 Grafana Cloud 中作为 [Grafana Cloud IRM](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt) 继续推进，把 on-call 管理与故障响应整合进一个统一方案。（全文分 4 个小节展开。）

---

许多用户告诉我们，他们仍想自托管 Grafana，并依赖 [Grafana Alerting](https://grafana.com/docs/grafana/latest/alerting/?pg=blog&plcmt=body-txt) 及早发现问题——但他们同时也需要用故障响应管理（incident response management，IRM）方案来升级与处理故障。

乍看之下，Grafana Cloud 的服务似乎只在你运行 Grafana Cloud 实例时才能用。但好消息是：**你可以把自托管的 Grafana（OSS 或 Enterprise）连接到 Grafana Cloud IRM。**

想自己试试吗？Grafana Cloud 的[永久免费套餐](https://grafana.com/auth/sign-up/create-user?pg=blog&plcmt=body-txt)包含三个活跃 IRM 用户，所以你可以立即上手试用。

## 为什么用 IRM 方案处理告警？

告警是可观测性的第一道防线。当某件事即将出问题时，你的告警系统应该做两件事：

1. 检测出问题。
2. 通知到对的人。

Grafana Alerting 在通知侧给了你很多选择。你可以把告警发到 Slack、Microsoft Teams、邮件、PagerDuty、Amazon SNS、Jira、webhook、Grafana Cloud IRM 以及更多渠道。我们把这些渠道称为[联系点（contact point）](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/?pg=blog&plcmt=body-txt)。

但发出告警只是故事的一半。

当**真正的故障发生**时——尤其是在非工作时间——你需要的不只是一条 Slack 提醒。你需要结构：明确的责任归属、升级路径、on-call 排班，以及协调响应的流程。

这正是 Grafana Cloud IRM 这类方案的设计目标，它提供关键能力来支撑并规范团队流程：

- **On-call 排班**：定义轮班、交接与基于时间的升级逻辑。
- **升级链**：按自定义内部策略路由告警。
- **多渠道寻呼**：通过电话或移动 App 等紧急渠道通知响应者。
- **故障追踪**：把故障关联到你现有的告警与 dashboard。
- **服务归属模型**：把告警绑定到服务、团队与负责人——而不只是单个用户。
- **内置复盘**：回顾时间线、响应者与动作，以便事后学习。

## 集成如何工作

从高层看，Grafana OSS（或 Grafana Enterprise）通过一个 webhook 端点把告警通知发送到 Grafana Cloud IRM。

配置很简单：

1. 在你的 Grafana Cloud IRM 实例中，建立一个 **Alertmanager 集成**来接收告警。
2. 在你自托管的 Grafana Alerting 实例中，建立一个指向该 IRM 集成端点的 **webhook 联系点**。

这段短视频演示了配置过程并测试了集成：

该集成开箱即用。Grafana Cloud IRM 理解 Grafana Alerting 使用的默认 webhook 格式。无需自定义 payload、模板或代理。

告警只单向流动：从你的本地 Grafana 进入 Grafana Cloud IRM，而不是反过来。你的 dashboard、告警规则与告警评估全部留在本地 Grafana 实例中——你只是把故障响应外包给了一个专门为此打造的工具。

## 配置哪些告警应该寻呼团队

告警应当指示真实问题、应当可行动，但并不是每条告警都需要在凌晨三点把人叫醒。

Grafana Cloud IRM 通过[升级链](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/escalation-routing/escalation-chains/?pg=blog&plcmt=body-txt)与[路由模板](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/configure/escalation-routing/alert-routing/?pg=blog&plcmt=body-txt)为处理告警与故障提供了很大灵活性。它还支持两种[通知类型](https://grafana.com/docs/grafana-cloud/alerting-and-irm/irm/manage/notifications/notification-rules/?pg=blog&plcmt=body-txt)——"Default" 与 "Important"——让每个 IRM 用户能配置各自的通知偏好。

你的一些告警可能只与瞬时问题或不太关键的情况有关，无需立即响应；而另一些则标志着需要协调响应的真实生产问题。**Grafana Cloud IRM 是为后者打造的。**

所以在把所有东西都接到 Grafana Cloud IRM 之前，先花点时间决定哪些告警规则真的应该寻呼你的团队。把低优先级告警排除在升级链之外，有助于 on-call 工程师保持专注。

确定哪些告警应当升级之后，在 Grafana Alerting 中有两种方式把告警转发到 Grafana Cloud IRM：

1. 在**告警规则配置**中直接选择 IRM webhook 联系点。这是把特定规则接到 IRM 集成最简单的方式。
2. 用**[通知策略](https://grafana.com/docs/grafana/latest/alerting/fundamentals/notifications/notification-policies/?pg=blog&plcmt=body-txt)**，按 `severity`、`service` 或 `team` 等 label 路由告警。这个选项更灵活，也便于扩展你的告警体系。

### 用心跳监控你的故障流水线

运行 Grafana 时，很容易假定一切都会正常。但如果不正常呢？

自托管 Grafana 带来一定的运维负担，而构建可靠可观测性栈的一部分就是为宕机与故障做计划。如果你的 Grafana 实例挂了，告警规则可能停止运行——你就错过了快速响应关键告警的机会。

Grafana Cloud IRM 中的心跳监控能帮上忙。你可以在告警变沉默之前捕获告警工作流的失败。

它的工作方式是这样：如果 Grafana Cloud IRM 在设定周期内没有收到任何告警，它会自动创建一个故障。例如，心跳期望每 10 分钟收到一条告警，那么你就创建一条"假"告警，每 5 分钟触发一次来满足这项检查。

你在这里监控的不是服务——而是**从告警到故障的整条流水线本身**。

设置心跳监控的方法：

1. 在你的 IRM Alertmanager 集成中启用 **Heartbeat Monitoring**。
2. 设置预期接收告警的频率（例如每 5 或 10 分钟一次）。
3. 在你自托管的 Grafana 实例中，创建一条**持续触发的告警规则**，间隔要短于心跳频率。

逐步操作指引与更多细节，请查看[文档](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/configure-irm/?pg=blog&plcmt=body-txt#enable-heartbeat-monitoring-in-grafana-irm-optional)。

## 收尾

是的，**Grafana OSS 与 Grafana Enterprise 可以和 Grafana Cloud IRM 一起用**。

Grafana Alerting 与 Grafana Cloud IRM 是互补的方案——你不必完全迁移到 Cloud 就能用上 Grafana Cloud IRM 的故障响应能力。只需接一个 webhook 集成、路由正确的告警，然后让 Grafana Cloud IRM 用自定义升级链处理它们，实现有协调的团队响应。

完整配置细节见[将 Grafana OSS 配置到 Grafana Cloud IRM 的文档](https://grafana.com/docs/grafana/latest/alerting/configure-notifications/manage-contact-points/integrations/configure-irm/?pg=blog&plcmt=body-txt)。

*[Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt) 是上手指标、日志、Trace、dashboard 等能力最简单的方式。我们提供慷慨的永久免费额度以及适合各种用例的套餐。[立即免费注册！](https://grafana.com/auth/sign-up/create-user/?pg=blog&plcmt=body-txt)*

---

下图示意自托管 Grafana 与 Grafana Cloud IRM 的职责划分，以及心跳监控如何覆盖整条链路：

```
  自托管环境（你的机房/集群）                          Grafana Cloud
 ┌──────────────────────────────────────┐        ┌─────────────────────────────┐
 │ Grafana OSS / Enterprise             │        │ Grafana Cloud IRM           │
 │                                      │        │                             │
 │ ┌──────────────────────────────────┐ │        │ ┌─────────────────────────┐ │
 │ │ 数据源（Prometheus/Loki/…）      │ │        │ │ Alertmanager 集成       │ │
 │ └──────────┬───────────────────────┘ │        │ │  ├ Heartbeat Monitoring │ │
 │            │ 查询                     │        │ └───────────┬─────────────┘ │
 │            ▼                          │        │             ▼               │
 │ ┌──────────────────────────────────┐ │ webhook │ ┌─────────────────────────┐ │
 │ │ Grafana Alerting                 │ │  HTTPS  │ │ 升级链 / 路由模板       │ │
 │ │  告警规则评估                     │─┼────────▶│ │  ├ Default 通知         │ │
 │ │  通知策略（按 label 路由）        │ │ 单向    │ │  ├ Important 通知       │ │
 │ │  联系点 = IRM webhook            │ │        │ └───────────┬─────────────┘ │
 │ └──────────────────────────────────┘ │        │             ▼               │
 │                                      │        │  电话 / 移动 App / 排班     │
 │ ① 持续触发的"假"告警（每 5 分钟）    │        │             ▼               │
 │         │                            │        │  故障（Incident）+ 复盘     │
 │         └─── 作为心跳信号 ───────────┼───────▶│                             │
 └──────────────────────────────────────┘        └─────────────────────────────┘
        │                                                        │
        └────────── 若 IRM 在周期内未收到告警 ────────────────────┘
                     → 自动创建故障（说明告警流水线断了）
```

> 💡 **译注**：心跳监控解决的是一个很隐蔽的失效模式：**告警系统自己挂了**。这时候"没有告警"看起来和"一切正常"完全一样，是最危险的状态——静默失败。用一个必定按时到达的假信号来探测，就能把"沉默"和"健康"区分开。这也是 Prometheus 生态里 `Watchdog` / `DeadMansSwitch` 告警的同一种思路。

> 💡 **译注**：注意"告警只单向流动"这条设计约束。IRM 不回写本地 Grafana，意味着你的规则、评估、状态全在本地，IRM 只承担"接到告警之后"的部分。好处是职责清晰、本地 Grafana 不需要开放入向流量；代价是故障的根因分析仍需回到本地 Grafana 的 dashboard 去看（文中也提到 IRM 可以把故障关联到 dashboard）。

> 💡 **译注**：文章反复强调"**不是每条告警都该寻呼**"，这是 on-call 体系里最容易被忽视的成本。告警疲劳（alert fatigue）一旦形成，工程师会开始忽略通知，真正重要的告警反而被埋掉。用通知策略按 `severity`/`service`/`team` 分流、把低优先级留在本地、只把需要协调响应的送进升级链，是维持 on-call 有效性的关键。

> 💡 **译注**：Grafana OnCall OSS 进入维护模式、功能在 Grafana Cloud IRM 中继续演进——这条背景解释了本文的存在意义：它本质上是一份**迁移路径说明**，告诉你自托管用户不必被迫整体上云，只需把故障响应这一段接出去。

---

## 总结

**关键结论**

- 例如，心跳期望每 10 分钟收到一条告警，那么你就创建一条"假"告警，每 5 分钟触发一次来满足这项检查
- 2. 设置预期接收告警的频率（例如每 5 或 10 分钟一次）
- 1. 在你的 Grafana Cloud IRM 实例中，建立一个 Alertmanager 集成来接收告警

**行文脉络**

- 为什么用 IRM 方案处理告警？
- 集成如何工作
- 配置哪些告警应该寻呼团队
- 收尾

*（本段由正文结构与核心要点自动整理。）*
