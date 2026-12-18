# 用 Grafana Cloud Service Center 改进服务可靠性与运维文化

> 原文标题：Improve service reliability and ops culture with Grafana Cloud Service Center
> 原文链接：https://grafana.com/blog/improve-service-reliability-and-ops-culture-with-grafana-cloud-service-center/
> 发布日期：2025-12-01

---


## 核心要点

- "三个九"或 99.9% 是高可用服务的行业标准基线，不过有些服务负责人可能希望达到更高的可用性目标
- 总是设法用好剩余的错误预算，让工程师能专注于其他服务、新增功能，而不是把每条告警都当成火警
- 但你应该如何决定 SLO 设在哪里？
- 确保在持续为客户提供更好体验的同时不制造过多噪音
- 事故解决之后，人很容易就回到日常任务去——工程师累了，服务"修好了"，预算也不再消耗

## 导读

Service Center 让这些对话更容易、更由数据驱动、也更有影响力。它把过去散落在各个仪表盘和工具里的东西，转变成单一、共享的运营健康视图。（全文分 2 个小节展开。）

---

通过把过去分散在不同工具与仪表盘中的数据集中起来，Service Center 帮助团队快速回答这些关键问题：

- 我们的服务这周表现如何？
- 它归谁负责？谁在 on-call？
- 哪里坏了？哪里在改善？
- 我们下一步该聚焦什么？

下图示意 Service Center 如何把各类信号汇聚到一个"服务页"：

```
   ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐
   │  SLO     │  │ Alerting │  │ Incidents│  │ OnCall   │
   └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘
        │             │             │             │
        └─────────────┴──────┬──────┴─────────────┘
                             │ 按 service_name 聚合
                             ▼
                   ┌────────────────────────┐
                   │   Service Center 页面  │
                   │  · SLO 达成与预算     │
                   │  · 事故与跟进任务      │
                   │  · 值班负载            │
                   │  · 成本 / 资源         │
                   └────────────────────────┘
```

`service_name` label 是把 SLO、告警、事故和值班信息串到同一个服务定义上的关键。

## 幕后示例：我们如何使用 Service Center

为了具体说明 Service Center 能怎样帮上忙，我想分享一些内部案例。毕竟我们坚信运营卓越评审（operational excellence review）是让服务保持高性能、让工程师保持愉快心情的基石，所以 Grafana SLO 团队已经把 Service Center 作为每周评审的主要信息来源。

### 设定并达成目标

我们对 SLO 的要求很激进——从不自满，总是设法用好剩余的错误预算，让工程师能专注于其他服务、新增功能，而不是把每条告警都当成火警。

但你应该如何决定 SLO 设在哪里？

我们建议从 99% 的服务可用性目标起步，作为一个可达成的 SLO，再根据每个服务的需求和真实表现上下调整。"三个九"或 99.9% 是高可用服务的行业标准基线，不过有些服务负责人可能希望达到更高的可用性目标。你也可以用我们的预测能力，看看实际达成 SLO 的概率。

设定高但有挑战的服务目标，让我们的工程师能持续改进可靠性而不会燃尽。如果你发现某些 SLO 从未消耗过任何预算，那你可能追踪了错误的指标，或者目标百分比不够激进。Grafana SLO 团队每周评审 SLO，逐个走过服务页，查看上周的表现。我们调整 SLO 与告警，确保在持续为客户提供更好体验的同时不制造过多噪音。

### 改进事故响应运营

事故是我们关注的第二块。所有在服务页时间范围内打了该服务标签的 Incident 都会被评审。事故解决之后，人很容易就回到日常任务去——工程师累了，服务"修好了"，预算也不再消耗。但这些修复往往是在匆忙中做的，本意是"之后再补上真正的修复"。

取决于事故的性质，可能需要更好的 SLI、更好的告警，或后续的改动。回顾以往事故并确保其任务被完成，是 SLO 团队运营评审的重要部分。我们希望从事故中学习并防止复发；计划内的修复总比凌晨三点的寻呼更轻松。

### 防止燃尽

我们最后一项服务检查，是确保没有工程师被压垮。我们的服务页会显示每位工程师被寻呼的频率，以及设定时间窗口内触发了多少个告警组。

我们会评审每位工程师的 Grafana Cloud IRM 告警组。如果某个人承担了 on-call 工作的大部分压力，他可能正在默默受苦。没人愿意主动说"我活太多了"，尤其是当自己被寻呼的那部分服务正是自己设计的时候。

确保工作在你的工程师之间均匀分布，有助于防止燃尽，并提升团队的整体工程文化。Service Center 让我们非常容易衡量负载均衡情况，并在难熬的 on-call 周手动轮换排班。

### 面向利益相关者的自助落地页

在 Service Center 中定义我们的服务，让工程师可以专注于构建和修复，同时也让利益相关者能直接访问他们需要的信息。Service Center 免去了团队为利益相关者整理资源的麻烦，即时提供关于服务性能与可靠性的更新。利益相关者可以访问专用的服务页获取性能洞察、找到处理紧急问题的 on-call 人员，并查看成本或资源消耗仪表盘。

过去，利益相关者依赖聊天频道求助，需要我们团队手工收集月度/季度数据。通过在 Service Center 中定义服务，工程师可以优先处理开发与问题解决，而利益相关者也能直接拿到关键信息。

## 今天就上手 Service Center

Grafana Service Center 对所有 Grafana Cloud 客户免费。服务页由用户创建，也可以通过我们的 [Backstage 模块](https://grafana.com/docs/grafana-cloud/alerting-and-irm/service-center/services/?pg=improve-service-reliability-and-ops-culture-with-grafana-cloud-service-center&plcmt=in-text)拉取进来。

服务页使用 `service_name` label，所以上手第一件事，就是确认你的 SLO、告警和事故都带有与 Service Center 标识对象中设置的一致的 `service_name` label。仪表盘随后通过 dashboard tags 同步，而 OnCall 信息则来自创建服务定义时添加的团队。

虽然我们尚未打通到你在 Grafana Cloud 中的各项可观测性服务（Application Observability、Kubernetes Monitoring、Frontend Observability、Cloud Provider Observability 和 Database Observability），但我们确实利用了服务的静态元数据链接，把 URL 加到我们的 Kubernetes Monitoring 仪表盘与实体目录页面中。这样就能方便地导航到 Grafana Cloud 开箱即用、有明确观点的那些区域。

想进一步了解如何使用 Service Center，现在就查阅[我们的文档](https://grafana.com/docs/plugins/grafana-slo-app/latest/service-center/?pg=improve-service-reliability-and-ops-culture-with-grafana-cloud-service-center&plcmt=in-text)。

> 💡 **译注**：SLO 的"错误预算"（error budget）= 1 − SLO 目标。例如 99.9% 的 30 天窗口约有 43 分钟不可用预算。预算长期不消耗通常说明目标过松或指标选错；预算瞬间燃尽则说明目标过紧或系统确实不稳，两种情况都需要回头审视 SLI 定义。

---

## 总结

**关键结论**

- "三个九"或 99.9% 是高可用服务的行业标准基线，不过有些服务负责人可能希望达到更高的可用性目标
- 总是设法用好剩余的错误预算，让工程师能专注于其他服务、新增功能，而不是把每条告警都当成火警
- 但你应该如何决定 SLO 设在哪里？

**行文脉络**

- 幕后示例：我们如何使用 Service Center
- 今天就上手 Service Center

*（本段由正文结构与核心要点自动整理。）*
