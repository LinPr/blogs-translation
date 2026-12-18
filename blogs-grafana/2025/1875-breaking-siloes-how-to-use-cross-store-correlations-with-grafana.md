# 拆掉孤岛：如何在 Grafana 中使用跨存储关联（cross-store correlations）

> 原文标题：Breaking siloes: How to use cross-store correlations with Grafana
> 原文链接：https://grafana.com/blog/breaking-siloes-how-to-use-cross-store-correlations-with-grafana/
> 发布日期：2025-11-21

---


## 核心要点

- 一个存放指标的地方：如前所述，本文我用 VictoriaMetrics。我把它部署在 k3d 集群里
- 时间范围与 label 值会自动带过去——不用复制粘贴，也不用新增 agent
- 无论你已经在用什么指标后端，只需一点配置，就能在出问题时获得超出投入的速度提升
- 一个小 demo 应用：我们需要一个暴露 Prometheus 指标、并写日志的应用
- Grafana 很擅长在自家的后端（Grafana Loki、Grafana Mimir、Grafana Tempo）之间跳转信号

## 导读

Grafana 很擅长在自家的后端（Grafana Loki、Grafana Mimir、Grafana Tempo）之间跳转信号。但你的数据不一定非得放在那里，才能获得同样顺畅的工作流。（全文分 3 个小节展开。）

---

毕竟，我们对"big tent"理念不是嘴上说说——无论你有什么类型的数据、把它存在哪里，我们都想满足用户的多样需求。

帮助我们做到这一点的方式之一就是[关联（correlations）](https://grafana.com/docs/grafana/latest/administration/correlations/?pg=blog&plcmt=body-txt)：这是 Grafana 中的一个功能，让你一键从图表跳到日志或 trace。时间范围与 label 值会自动带过去——不用复制粘贴，也不用新增 agent。

在这篇博客里，我会演示在 Grafana 中把关联用于第三方数据有多简单。虽然示例里我用的是 VictoriaMetrics，但同样的原理也适用于你喜欢的任何数据源。

下图示意关联在图表与日志/链路之间的跳转：

```
   ┌───────────────────────┐
   │  Metrics 面板（尖峰） │
   │  VictoriaMetrics      │
   └───────────┬───────────┘
               │ 点击 + 携带 time range / labels
               ▼
   ┌───────────────────────┐        ┌───────────────────────┐
   │  Logs（Grafana Cloud  │  或    │  Traces（Tempo）      │
   │  Logs / Loki）        │        │                       │
   └───────────────────────┘        └───────────────────────┘
```

关联本质上是一条带变量替换的链接，因此目标可以是日志、trace、profile 甚至 runbook。

## 为什么应该在 Grafana 中使用关联

关联把"多工具排查"变成了一次有引导的跳转：点一下尖峰，落到真正相关的那几条日志上，思路不中断。无论你已经在用什么指标后端，只需一点配置，就能在出问题时获得超出投入的速度提升。

而且因为关联本质上只是由变量和可选 transformation 驱动的链接，你可以随时间不断扩展它们——扩展到 trace、profile 或 runbook——不需要额外步骤。

## 前置条件

跟着做，你需要：

- **一个 Grafana Cloud stack：** 它让你能用上 Grafana 和 Grafana Cloud Logs（由 Loki 驱动）。如果你还没有账号，[永久免费额度](https://grafana.com/get/?pg=blog&plcmt=body-txt)是个不错的起点。
- **一个存放指标的地方**：如前所述，本文我用 VictoriaMetrics。我把它部署在 k3d 集群里。
- **一个小 demo 应用**：我们需要一个暴露 Prometheus 指标、并写日志的应用。

> **关于连通性的说明：** 由于我的 Grafana Cloud UI 在公网上，而 VictoriaMetrics 在我本地集群里，我需要安全地暴露 VictoriaMetrics。这个例子里我用了一个名为 Private Data Source Connect 的独立 agent，它为这个目的建立 SSH 隧道。更多信息请查阅[对应文档](https://grafana.com/docs/grafana-cloud/connect-externally-hosted/private-data-source-connect/?pg=blog&plcmt=body-txt)。

## 我用到的工具

**1. VictoriaMetrics（metrics）：** 用 vmagent 和 VMSingle 安装 Kubernetes 栈：

> 💡 **译注**：Private Data Source Connect（PDC）是 Grafana Cloud 提供的反向隧道方案，在客户网络内跑一个 agent，主动连到 Grafana Cloud，从而让 Cloud 侧的 Grafana 访问内网数据源，无需开放入向端口。它与 correlations 无直接关系，只是本例为了打通网络才用到。

---

## 总结

**关键结论**

- 一个存放指标的地方：如前所述，本文我用 VictoriaMetrics。我把它部署在 k3d 集群里
- 时间范围与 label 值会自动带过去——不用复制粘贴，也不用新增 agent
- 无论你已经在用什么指标后端，只需一点配置，就能在出问题时获得超出投入的速度提升

**行文脉络**

- 为什么应该在 Grafana 中使用关联
- 前置条件
- 我用到的工具

*（本段由正文结构与核心要点自动整理。）*
