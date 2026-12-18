# 冲刺 HTTP 语义约定稳定化

> 原文标题：Final push to HTTP semantic convention stability
> 原文链接：<https://opentelemetry.io/blog/2023/http-conventions-stability/>
> 发布日期：2023-01（文中未明确完整日期，启动日期为 1 月 30 日）

---

## 核心要点

- 周一 太平洋时间 下午 3:00–3:30
- 周三 太平洋时间 下午 3:00–3:30
- 周五 太平洋时间 上午 9:30–10:00
- 按照最近提出的 语义约定流程，HTTP 语义约定稳定化工作组将在未来六周内每周开会三次（自 1 月 30 日起），逐一处理剩余的 issue 列表
- 如果你有兴趣参与工作组，请参加自太平洋时间 1 月 30 日周一下午 3 点起、为期六周（每周一、三、五）的会议

## 导读

OpenTelemetry 社区正在开始最后的冲刺，目标是宣布 HTTP [tracing](https://opentelemetry.io/docs/specs/semconv/http/http-spans/) 与 [metrics](https://opentelemetry.io/docs/specs/semconv/http/http-metrics/) 的语义约定（semantic conventions）稳定化！

---

> 💡 **译注**：**Semantic Conventions（语义约定 / SemConv）** 是 OTel 为各类场景（HTTP、数据库、消息系统等）统一约定的属性名称与取值规范。某个约定被标记为 stable（稳定），意味着它的 API/字段已定型，后续只会做向后兼容的变更，生产环境可放心依赖。这是 OTel 各功能走向 GA 的关键里程碑。

按照最近提出的 [语义约定流程](https://docs.google.com/document/d/1ghvajKaipiNZso3fDtyNxU7x1zx0_Eyd02OGpMGEpLE)，HTTP 语义约定稳定化工作组将在未来六周内每周开会三次（自 1 月 30 日起），逐一处理剩余的 [issue 列表](https://github.com/orgs/open-telemetry/projects/41/views/1)。该小组会为宣布 HTTP 语义约定稳定之前需要进行的任何改动提交 spec PR。

完成后，社区将有四周时间审阅并对工作组提交的最终 PR 集合给出反馈。

最后，工作组与 spec approver 将有两周时间清理并合并最终的 spec PR，并将 HTTP 语义约定标记为 stable。

如果你有兴趣参与工作组，请参加自太平洋时间 1 月 30 日周一下午 3 点起、为期六周（每周一、三、五）的会议：

- 周一 太平洋时间 下午 3:00–3:30
- 周三 太平洋时间 下午 3:00–3:30
- 周五 太平洋时间 上午 9:30–10:00

Zoom 链接等详情请见 [OpenTelemetry 日历](https://github.com/open-telemetry/community#calendar)。

下图示意本次稳定化的时间安排：

```
   第1-6周                第7-10周               第11-12周
┌─────────────────┐   ┌──────────────────┐   ┌─────────────────┐
│ 工作组每周3次会  │   │ 社区审阅与反馈    │   │ 清理、合并并标记  │
│ 处理剩余 issue   │──▶│ 最终 PR 集合      │──▶│ HTTP SemConv     │
│ 提交 spec PR     │   │                  │   │ 为 stable        │
└─────────────────┘   └──────────────────┘   └─────────────────┘
```

---

## 总结

**关键结论**

- 周一 太平洋时间 下午 3:00–3:30
- 周三 太平洋时间 下午 3:00–3:30
- 周五 太平洋时间 上午 9:30–10:00

*（本段由正文结构与核心要点自动整理。）*
