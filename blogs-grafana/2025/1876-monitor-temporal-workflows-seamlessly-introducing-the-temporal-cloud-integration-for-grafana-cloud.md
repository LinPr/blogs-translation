# 无缝监控 Temporal 工作流：Grafana Cloud 的 Temporal Cloud 集成登场

> 原文标题：Monitor Temporal workflows seamlessly: Introducing the Temporal Cloud integration for Grafana Cloud
> 原文链接：https://grafana.com/blog/monitor-temporal-workflows-seamlessly-introducing-the-temporal-cloud-integration-for-grafana-cloud/
> 发布日期：2025-11-24

---


## 核心要点

- 今天，我们很高兴分享与 Grafana Labs 的新合作：把对 Temporal Cloud 指标的原生支持引入 Grafana Cloud
- 新增 temporal_task_queue 与 temporal_workflow_type 等维度，获得更深入的可见性
- 提升延迟分位数（latency percentile）的准确性
- Temporal Cloud 是 Temporal 的托管版本，在提供同样可靠性与可扩展性的同时，免去了管理 Temporal 核心服务与基础设施的运维负担
- 预置仪表盘无需自定义配置即可提供对系统健康、性能与 Workflow 效率的即时洞察

## 导读

*Nishad Krishnan 是 [Temporal Technologies](https://temporal.io) 的软件工程师，专注于可观测性，并让"未知的未知"稍微不那么未知。*（全文分 1 个小节展开。）

---

在 Temporal Technologies，我们的目标是让开发者构建和运维可靠、可扩展的应用变得更容易，同时不牺牲生产力。我们的平台 [Temporal](https://temporal.io/) 帮助确保代码一旦开始运行就执行到完成，无论耗时多长、中间出现什么失败。

[Temporal Cloud](https://temporal.io/cloud) 是 Temporal 的托管版本，在提供同样可靠性与可扩展性的同时，免去了管理 Temporal 核心服务与基础设施的运维负担。

今天，我们很高兴分享与 Grafana Labs 的新合作：把对 Temporal Cloud 指标的原生支持引入 [Grafana Cloud](https://grafana.com/products/cloud/?pg=blog&plcmt=body-txt)。这项集成让团队可以在已有的 Grafana Cloud 仪表盘中，用简单的方式可视化、监控并告警 Temporal Workflow 的健康状况。

下图示意指标从 Temporal Cloud 流入 Grafana Cloud 的路径：

```
   ┌──────────────────────┐        ┌───────────────────────────┐
   │   Temporal Cloud     │OpenMetrics│  Grafana Cloud          │
   │  · Workflows         │────────▶│  · Integration（托管采集）│
   │  · Task Queues       │        │  · 预置仪表盘             │
   │  · 容量消耗          │        │  · Alerting               │
   └──────────────────────┘        └─────────────┬─────────────┘
                                                 ▼
                                         ┌──────────────┐
                                         │ Grafana UI   │
                                         └──────────────┘
```

客户侧无需自建采集器，集成由 Grafana Cloud 托管抓取，开箱即可看到 Workflow 健康度。

## Grafana Cloud 的 Temporal Cloud 集成主要特性

大规模运行 Temporal [Workflow](https://docs.temporal.io/workflows) 需要对执行、[Task Queue](https://docs.temporal.io/task-queue) 和容量消耗有清晰洞察。借助新的 [Temporal Cloud integration for Grafana Cloud](https://grafana.com/docs/grafana-cloud/monitor-infrastructure/integrations/integration-reference/integration-temporal/?pg=blog&plcmt=body-txt)，你可以在几分钟内获得这份可见性——不需要额外基础设施。轻松可视化 Workflow 健康度、监控 Task Queue 积压、跟踪服务延迟，并在 Grafana Cloud 内发现隐藏的瓶颈。

### 更新的指标

有了这项集成，Temporal Cloud 客户可以获得更丰富、更准确的[指标套件](https://docs.temporal.io/production-deployment/cloud/metrics/openmetrics/metrics-reference)，现在直接在 Grafana Cloud 中可用。亮点包括：

- 新增 `temporal_task_queue` 与 `temporal_workflow_type` 等维度，获得更深入的可见性。
- 提升延迟分位数（latency percentile）的准确性。
- 增强对运营性与 Workflow 性能指标的覆盖。

这些改进让你更容易理解 Temporal 工作负载在规模化下的行为，并快速识别趋势或瓶颈。

### 毫不费力的可观测性

预置仪表盘无需自定义配置即可提供对系统健康、性能与 Workflow 效率的即时洞察。

团队可以在几分钟内监控 Task Queue 积压、容量使用率、Workflow 成功率等关键 Temporal Cloud 指标。该集成提供了精心调校的监控方案的全部价值，同时免去了从零构建仪表盘或管理可视化逻辑的需要。

> 💡 **译注**：Temporal 的核心抽象是 Workflow（持久化的工作流执行）、Activity（可重试的副作用操作）和 Task Queue（worker 拉取任务的队列）。Task Queue 积压与 Schedule-to-Start 延迟是判断 worker 容量不足的两个最直接信号。

---

## 总结

**关键结论**

- 今天，我们很高兴分享与 Grafana Labs 的新合作：把对 Temporal Cloud 指标的原生支持引入 Grafana Cloud
- 新增 temporal_task_queue 与 temporal_workflow_type 等维度，获得更深入的可见性
- 提升延迟分位数（latency percentile）的准确性

**行文脉络**

- Grafana Cloud 的 Temporal Cloud 集成主要特性

*（本段由正文结构与核心要点自动整理。）*
