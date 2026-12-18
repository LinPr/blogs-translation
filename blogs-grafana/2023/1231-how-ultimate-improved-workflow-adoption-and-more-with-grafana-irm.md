# Ultimate 如何用 Grafana IRM 改善工作流、提升采用率以及更多

> 原文标题：How Ultimate improved workflow, adoption, and more with Grafana IRM
> 原文链接：https://grafana.com/blog/how-ultimate-improved-workflow-adoption-and-more-with-grafana-irm/
> 发布日期：2023-07-01

---


## 核心要点

- 下图示意 Ultimate 的可观测性栈演进（实线为已用，虚线为计划）
- 缺 trace 时的典型困境是：日志能告诉你「哪台机器在报错」，指标能告诉你「错误率什么时候涨的」，但「一次请求究竟在哪一跳变慢」只能靠猜
- 补上 trace 后，这三者才第一次能串成完整链路，MTTR 的下降也正是从这一步开始

## 导读

下图示意 Ultimate 的可观测性栈演进（实线为已用，虚线为计划）；缺 trace 时的典型困境是：日志能告诉你「哪台机器在报错」，指标能告诉你「错误率什么时候涨的」，但「一次请求究竟在哪一跳变慢」只能靠猜；补上 trace 后，这三者才第一次能串成完整链路，MTTR 的下降也正是从这一步开始。

---

**在技术团队中的采用情况如何？**

**Ravula：** 我们希望做一个非常精简的平台团队：让产品团队能自助服务，但不会事事手把手带他们。在引入 Grafana Cloud 之后某个时间点，文化上发生了变化，他们开始说：「我们可以自己做。」Alex 举的那个例子非常关键，因为有时候我们觉得 Customer Success 团队对 Grafana Cloud——尤其是 [Grafana Alerting](https://grafana.com/docs/grafana-cloud/alerting/?pg=blog&plcmt=body-txt)——的投入度比工程师自己还高。这反过来给工程师带来了压力，他们会说：「嘿，这些人都能自己搞，我们为什么不能自己做，并把我们的平台做得更好？」

> #### 用数字说话
>
> **仪表盘**
>
> 1. 旧系统：约 20 个
> 2. Grafana Cloud：70 个
>
> **活跃用户**
>
> 1. 旧系统：约 15 人
> 2. Grafana Cloud：约 50 人
>
> **日志量**
>
> 1. 旧系统：7.8GB（有波动）
> 2. Grafana Cloud：28GB
>
> **数据源**
>
> 1. 旧系统：1 个
> 2. Grafana Cloud：22 个；包括 Google Cloud Logs、Google Cloud Monitoring、GitHub 统计与发布、Sentry issues、Apache DevLake 等等。

> 💡 **译注**：这组数字里最值得注意的是「数据源 1 → 22」。把数据源数量当成一个成熟度信号来看，它其实说明了可观测性平台演进的典型路径：
>
> - **单数据源阶段**：平台只接了指标库（或只接了日志），排障时必须切到别的系统去看另一半证据，于是「关联分析」全靠人脑。
> - **多数据源阶段**：指标、日志、CI/CD（GitHub）、错误追踪（Sentry）、研发效能（DevLake）都进同一个 Grafana 实例，才可能在同一张仪表盘上做「发布版本 → 错误率 → 日志」的跨源对照。
>
> 顺带解释一下 **IRM**（Incident Response & Management，事件响应与管理）：它把「告警触发」之后的一整套流程纳入 Grafana——值班排班（on-call）、告警升级（escalation）、事件协作、事后复盘。它与 Grafana Alerting 的分工是：Alerting 负责「判断该不该叫人」，IRM 负责「叫谁、怎么叫、叫不到怎么办」。文中 Customer Success 团队比工程师更早重度使用 Alerting，正是 IRM 价值的常见信号——非工程角色往往更早感受到「告警到底有没有送到人手上」的痛。

**那么 Ultimate 与 Grafana Cloud 的下一步是什么？**

*（注：Ultimate 目前使用 [Grafana Cloud Logs](https://grafana.com/products/cloud/logs/?pg=blog&plcmt=body-txt)、[Grafana Cloud k6](https://grafana.com/products/cloud/k6/?pg=blog&plcmt=body-txt) 以及 Grafana 的 [IRM 工具](https://grafana.com/products/cloud/irm/?pg=blog&plcmt=body-txt)。接下来，他们打算采用 [Grafana Faro](https://grafana.com/oss/faro/?pg=blog&plcmt=body-txt)，并通过把 trace 推送到 [Grafana Cloud Traces](https://grafana.com/products/cloud/traces/?pg=blog&plcmt=body-txt) 来节省其 Sentry APM 服务的成本。）*

**Ravula：** 我们正在开始上线 Grafana Cloud Traces。这将成为最重要的增值项之一，因为它正是我们公司可观测性栈中长期缺失的那根支柱之一。等它到位之后，我们想看看在容量规划、性能瓶颈、故障排查与根因分析方面能在哪里做得更高效——这些甚至会影响到我们的 MTTR 以及其他 DevOps 指标。

下图示意 Ultimate 的可观测性栈演进（实线为已用，虚线为计划）：

```
                     已上线                          计划中
        ┌───────────────────────────┐    ┌───────────────────────────┐
        │  Grafana Cloud Logs       │    │  Grafana Cloud Traces     │
        │  （日志支柱）             │    │  （trace 支柱）           │
        ├───────────────────────────┤    ├───────────────────────────┤
        │  Grafana Cloud k6         │    │  Grafana Faro             │
        │  （性能测试）             │    │  （前端 RUM）             │
        ├───────────────────────────┤    └───────────────────────────┘
        │  Grafana IRM              │                 │
        │  （值班 / 升级 / 复盘）   │                 │
        └─────────────┬─────────────┘                 │
                      │                               │
                      ▼                               ▼
        ┌────────────────────────────────────────────────────────┐
        │              Grafana（统一查询与可视化）               │
        │   22 个数据源：GCP、GitHub、Sentry、DevLake …          │
        └────────────────────────┬───────────────────────────────┘
                                 ▼
                    容量规划 / 根因分析 / MTTR
```

缺 trace 时的典型困境是：日志能告诉你「哪台机器在报错」，指标能告诉你「错误率什么时候涨的」，但「一次请求究竟在哪一跳变慢」只能靠猜。补上 trace 后，这三者才第一次能串成完整链路，MTTR 的下降也正是从这一步开始。

---

## 总结

**关键结论**

- 下图示意 Ultimate 的可观测性栈演进（实线为已用，虚线为计划）
- 缺 trace 时的典型困境是：日志能告诉你「哪台机器在报错」，指标能告诉你「错误率什么时候涨的」，但「一次请求究竟在哪一跳变慢」只能靠猜
- 补上 trace 后，这三者才第一次能串成完整链路，MTTR 的下降也正是从这一步开始

*（本段由正文结构与核心要点自动整理。）*
