# ilert 如何通过 VictoriaMetrics 集成增强你的监控

> 原文标题：How ilert Can Help Enhance Your Monitoring With Its VictoriaMetrics Integration
> 原文链接：https://victoriametrics.com/blog/using-victoriametrics-and-ilert/
> 发布日期：2024-05-24

---


## 核心要点

- 这一集成对正在努力提升监控与告警能力的 DevOps 团队和 IT 专业人员来说，是一次重要的进步
- 它提供告警、on-call 管理与事件沟通等前沿功能
- ilert 允许把来自 VictoriaMetrics 数据的告警通过邮件、短信、电话或 Slack、Microsoft Teams 等平台内的私信发送出去
- 通过语音呼叫、短信、push、即时消息通知以及许多其他渠道选项，获得在 VictoriaMetrics 中检测到问题的告警
- 建立可循环的 on-call 排班，无需人工检查：轮到你的班次时 ilert 应用会通知你

## 导读

ilert 团队一直在开发 VictoriaMetrics 集成，作为其产品能力的一部分，今天我们很高兴通过这篇联合博文分享这个消息。（全文分 3 个小节展开。）

---

请继续阅读，了解 [ilert](https://www.ilert.com/?utm_campaign=VictoriaMetrics&utm_source=integration&utm_medium=organic) 的更多信息，以及这一新的 VictoriaMetrics 集成如何增强你的监控。

## 提升监控与告警能力

连续性与效率至关重要。先进的监控方案与响应迅速的告警系统相互配合，是维持系统完整性与性能的关键。以这一愿景为核心，ilert 很高兴揭晓其丰富集成目录中的最新成员：[VictoriaMetrics](https://victoriametrics.com/products/victoriametrics/)。这一集成对正在努力提升监控与告警能力的 DevOps 团队和 IT 专业人员来说，是一次重要的进步。

## ilert 事件管理平台

在日益数字化的世界里，确保系统稳定与性能是一项永无止境的任务。这正是 [ilert](https://www.ilert.com/?utm_campaign=VictoriaMetrics&utm_source=integration&utm_medium=organic) 登场的地方。

作为一个全方位的事件管理平台，ilert 深知在快节奏业务中不间断运行的重要作用。它提供告警、on-call 管理与事件沟通等前沿功能。当系统内发生事件时，ilert 确保被正确的人员及时收到通知并准备采取行动，把停机时间及其相关成本降到最低。

VictoriaMetrics 与 ilert 的集成营造出一个无缝环境，把实时指标转化为可行动的告警。这一强大组合确保关键事件永不被漏掉，使团队能及时响应并解决事件。该集成还增强了 on-call 管理，让团队以结构化、信息充分的方式处理监控异常，并确保始终有 on-call 专业人员待命处理任何异常情况。

通过 ilert 的 VictoriaMetrics 集成，你可以：

- 通过语音呼叫、短信、push、即时消息通知以及许多其他渠道选项，获得在 VictoriaMetrics 中检测到问题的告警。
- 建立可循环的 on-call 排班，无需人工检查：轮到你的班次时 ilert 应用会通知你。
- 利用状态页及时向客户与相关方通报事件。
- 使用 AI 功能快速完成事件沟通并撰写详尽的事后复盘（postmortem）。

[连接 VictoriaMetrics 与 ilert 的分步说明。](https://docs.ilert.com/integrations/victoria-metrics?utm_campaign=VictoriaMetrics&utm_source=integration&utm_medium=organic)

## ilert 如何增强 VictoriaMetrics 的功能

[VictoriaMetrics](https://victoriametrics.com/products/victoriametrics/) 与 ilert 的集成形成有力组合，不仅确保全面监控，还带来无与伦比的告警响应能力。

### 精准的实时告警

ilert 通过精细化的告警系统放大 VictoriaMetrics 的能力，把实时指标转化为可行动的告警。该集成让团队可以基于 VictoriaMetrics 数据设置自定义告警阈值，从而在指标出现显著偏离或异常时立即触发告警。ilert 允许把来自 VictoriaMetrics 数据的告警通过邮件、短信、电话或 Slack、Microsoft Teams 等平台内的私信发送出去。

使用该集成后，告警会自动升级，直到问题被确认。关键通知能迅速送达正确的团队成员，减少停机时间与相关成本。具有业务影响的告警可以转为事件，从而启用 ilert 大量用于快速事件响应的功能。

### 面向主动监控的 on-call 排班

ilert 为 VictoriaMetrics 的监控体系带来结构化的 on-call 排班。团队可以基于实时指标分配监控职责，确保始终有专家待命应对任何异常，维持系统不间断的可靠性与性能。

### 精简的沟通

该集成的一大突出优势是简化了关键事件期间的沟通渠道。VictoriaMetrics 用户现在可以通过状态页沟通事件详情，在不离开常用聊天工具的情况下协作解决事件，并启用 AI 功能大幅提速。这些以及更多功能现已在 ilert 中提供。

下图示意从指标采集到告警送达的完整链路：

```
   ┌────────────┐   scrape    ┌──────────────────┐   alert rule   ┌──────────┐
   │ 被监控目标  │────────────▶│  VictoriaMetrics │───────────────▶│  vmalert │
   └────────────┘             │  (存储 + 查询)    │                └────┬─────┘
                              └──────────────────┘                     │
                                                                       │ webhook
                                                                       ▼
                              ┌────────────────────────────────────────────────┐
                              │                  ilert                         │
                              │  告警去重 → 升级策略 → on-call 排班 → 通知渠道   │
                              └───────┬────────────┬────────────┬──────────────┘
                                      │            │            │
                                      ▼            ▼            ▼
                                  语音/短信    Slack/Teams   状态页 / AI 复盘
```

> 💡 **译注**：**on-call 排班（on-call schedules）** 与「告警升级（escalation）」是事件管理的两个独立机制：排班决定「此刻谁负责」，升级决定「多久没人响应就找下一层」。二者组合才能在无人确认时自动把告警推给后备人员，这是 ilert 这类平台相对「只发通知」的 webhook 的核心增值点。

- [victoriametrics](https://victoriametrics.com/blog/tags/victoriametrics/)
- [ilert](https://victoriametrics.com/blog/tags/ilert/)
- [monitoring](https://victoriametrics.com/blog/tags/monitoring/)
- [observability](https://victoriametrics.com/blog/tags/observability/)
- [devops](https://victoriametrics.com/blog/tags/devops/)
- [alerting](https://victoriametrics.com/blog/tags/alerting/)
- [metrics](https://victoriametrics.com/blog/tags/metrics/)
- [on-call](https://victoriametrics.com/blog/tags/on-call/)
- [management](https://victoriametrics.com/blog/tags/management/)
- [incident](https://victoriametrics.com/blog/tags/incident/)
- [communications](https://victoriametrics.com/blog/tags/communications/)

---

## 总结

**关键结论**

- 这一集成对正在努力提升监控与告警能力的 DevOps 团队和 IT 专业人员来说，是一次重要的进步
- 它提供告警、on-call 管理与事件沟通等前沿功能
- ilert 允许把来自 VictoriaMetrics 数据的告警通过邮件、短信、电话或 Slack、Microsoft Teams 等平台内的私信发送出去

**行文脉络**

- 提升监控与告警能力
- ilert 事件管理平台
- ilert 如何增强 VictoriaMetrics 的功能

*（本段由正文结构与核心要点自动整理。）*
